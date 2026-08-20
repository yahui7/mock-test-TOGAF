#!/usr/bin/env bash
# 用 certbot --webroot（HTTP-01）申请 Let's Encrypt 证书并完成 HTTPS 部署。
# 流程：
#   1) 校验 deploy/.env 与域名配置
#   2) 若已有 /etc/letsencrypt/live/<DOMAIN> 的有效证书 → 直接切 SSL 配置
#   3) 否则先用纯 HTTP 的 Nginx 配置启动容器（此时 http://<DOMAIN> 可访问）
#   4) certbot --webroot 经 80 端口的 /.well-known/acme-challenge/ 验证并签发
#   5) 切换 SSL 配置，nginx -s reload 热加载（零停机）
#   6) 安装自动续期：certbot.timer + 续期后重载容器 Nginx 的 deploy-hook
# 前置：域名 A 记录已解析到本机 IP；安全组放行 80/443。
# 用法：bash deploy/issue-cert.sh          （服务器上、项目根目录内执行）
set -euo pipefail

cd "$(dirname "$0")/.."
PROJ=$(pwd)

# ---------- 1. 读取配置（deploy/.env） ----------
if [ ! -f deploy/.env ]; then
  cp deploy/.env.example deploy/.env
  echo "已用 .env.example 生成 deploy/.env，请先编辑填入真实域名后重新运行。"
  exit 1
fi
set -a; . ./deploy/.env; set +a
: "${DOMAIN:?请在 deploy/.env 中设置 DOMAIN}"
if [ "$DOMAIN" = "example.com" ]; then
  echo "deploy/.env 中的 DOMAIN 还是默认值 example.com，请改为你的域名后重试。"
  exit 1
fi

mkdir -p deploy/nginx deploy/webroot

# ---------- 2. 确保 certbot 已安装 ----------
if ! command -v certbot >/dev/null 2>&1; then
  echo "==> 未检测到 certbot，尝试用 apt 安装…"
  apt-get update && apt-get install -y certbot || {
    echo "apt 安装失败。请手动安装 certbot（推荐：snap install certbot --classic）后重跑。"
    exit 1
  }
fi

# ---------- 3. 生成本次要用的 nginx 配置 ----------
render_nginx() {  # $1 = http | ssl
  if [ "$1" = http ]; then
    cp deploy/nginx.templates/http.conf deploy/nginx/default.conf
  else
    sed "s|__DOMAIN__|$DOMAIN|g" deploy/nginx.templates/ssl.conf > deploy/nginx/default.conf
  fi
  if [ "$1" = http ]; then
    echo "当前 Nginx 配置 => deploy/nginx/default.conf [纯 HTTP]"
  else
    echo "当前 Nginx 配置 => deploy/nginx/default.conf [SSL]"
  fi
}

# ---------- 4. 已有可信证书 → 直接切 SSL ----------
LIVE="/etc/letsencrypt/live/$DOMAIN"
if [ -f "$LIVE/fullchain.pem" ] && openssl x509 -in "$LIVE/fullchain.pem" -noout -checkhost "$DOMAIN" >/dev/null 2>&1; then
  echo "==> 检测到已有 $DOMAIN 证书，直接切换到 SSL 配置。"
  render_nginx ssl
  docker compose --env-file deploy/.env -f compose.prod.yaml up -d --build
  docker compose --env-file deploy/.env -f compose.prod.yaml exec frontend nginx -s reload 2>/dev/null || true
  echo "完成：https://$DOMAIN"
  exit 0
fi

# ---------- 5. 第一次签发：先以纯 HTTP 配置启动 ----------
render_nginx http
echo "==> 以纯 HTTP 配置启动容器（期间 http://$DOMAIN 可访问）"
docker compose --env-file deploy/.env -f compose.prod.yaml up -d --build
ok=0
for i in $(seq 1 40); do
  if curl -fsS http://127.0.0.1/health >/dev/null 2>&1; then ok=1; break; fi
  echo "  等待后端就绪 ($i)…"; sleep 1
done
if [ "$ok" != 1 ]; then
  echo "容器未就绪，请查看日志：docker compose --env-file deploy/.env -f compose.prod.yaml logs"
  exit 1
fi

# ---------- 6. certbot --webroot 签发 ----------
echo "==> certbot --webroot -d $DOMAIN （校验目录 $PROJ/deploy/webroot）"
CERTBOT_OPTS=(certonly --webroot -w "$PROJ/deploy/webroot" -d "$DOMAIN" --agree-tos -n)
if [ -n "${EMAIL:-}" ]; then
  CERTBOT_OPTS+=(--email "$EMAIL")
else
  CERTBOT_OPTS+=(--register-unsafely-without-email)
fi
if ! certbot "${CERTBOT_OPTS[@]}"; then
  echo
  echo "签发失败，请排查："
  echo "  1) 域名是否解析到本机 IP：dig +short $DOMAIN  （应为本 ECS 公网 IP）"
  echo "  2) 安全组/防火墙是否放行 80：curl -I http://$DOMAIN/.well-known/acme-challenge/"
  echo "  3) 看 Nginx 是否有报错：docker compose --env-file deploy/.env -f compose.prod.yaml logs frontend"
  echo "  4) Let's Encrypt 限频：一周内同一域名最多签发 5 张；过快请等待"
  exit 1
fi

# ---------- 7. 切换 SSL 配置并热加载 ----------
render_nginx ssl
docker compose --env-file deploy/.env -f compose.prod.yaml exec frontend nginx -s reload
echo "==> 已切换 SSL 配置并热加载"

# ---------- 8. 自动续期：deploy-hook + certbot.timer ----------
mkdir -p /etc/letsencrypt/renewal-hooks/deploy
cat > /etc/letsencrypt/renewal-hooks/deploy/99-togaf-reload.sh <<EOF
#!/usr/bin/env bash
# certbot 续期成功后自动热加载容器 Nginx（由 issue-cert.sh 生成）
cd "$PROJ" && docker compose --env-file deploy/.env -f compose.prod.yaml exec frontend nginx -s reload 2>/dev/null || true
EOF
chmod +x /etc/letsencrypt/renewal-hooks/deploy/99-togaf-reload.sh

if systemctl enable --now certbot.timer >/dev/null 2>&1; then
  echo "==> 已启用 certbot.timer（每日检查、到期前自动续期）"
else
  echo "==> 未找到 certbot.timer，请手动加 cron 续期："
  echo "    certbot renew --quiet"
fi

echo
echo "部署完成："
echo "  https://$DOMAIN   （80 自动跳 443）"
echo "  自检:  curl -f https://$DOMAIN/health"
echo "  续期演练（不实际申请）:  certbot renew --dry-run"
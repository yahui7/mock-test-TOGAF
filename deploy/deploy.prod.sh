#!/usr/bin/env bash
# 生产环境重部署（后端代码/题库更新后用）。要求配置与证书已在位。
# 首次部署且还没证书时请先运行：bash deploy/issue-cert.sh（会完成构建+签发+启动）。
# 用法：bash deploy/deploy.prod.sh   （服务器上、项目根目录内执行）
set -euo pipefail

cd "$(dirname "$0")/.."

# ---------- 读取配置 ----------
if [ ! -f deploy/.env ]; then
  cp deploy/.env.example deploy/.env
  echo "已生成 deploy/.env（默认配置），请编辑填写真实域名。"
fi
set -a; . ./deploy/.env; set +a
: "${DOMAIN:?请在 deploy/.env 中设置 DOMAIN}"
mkdir -p deploy/nginx deploy/webroot

# ---------- 生成/更新 Nginx 配置（有证书走 SSL，没证书走纯 HTTP 并给提示） ----------
LIVE="/etc/letsencrypt/live/$DOMAIN"
if [ -f "$LIVE/fullchain.pem" ] && openssl x509 -in "$LIVE/fullchain.pem" -noout -checkhost "$DOMAIN" >/dev/null 2>&1; then
  echo "==> 使用 SSL 配置（证书：$LIVE）"
  sed "s|__DOMAIN__|$DOMAIN|g" deploy/nginx.templates/ssl.conf > deploy/nginx/default.conf
else
  echo "==> 未检测到 $DOMAIN 的证书，先以纯 HTTP 配置启动（HTTPS 未启用）。"
  cp deploy/nginx.templates/http.conf deploy/nginx/default.conf
  echo "  提示：如需 HTTPS，请运行 bash deploy/issue-cert.sh"
fi

echo "==> 构建镜像（首次较慢）"
docker compose --env-file deploy/.env -f compose.prod.yaml build

echo "==> 拉起服务"
docker compose --env-file deploy/.env -f compose.prod.yaml up -d

echo "==> 容器状态："
docker compose --env-file deploy/.env -f compose.prod.yaml ps

echo "==> 快速自检："
curl -fsS http://127.0.0.1/health && echo " <- 后端健康(HTTP:80)"
echo "查看日志：docker compose --env-file deploy/.env -f compose.prod.yaml logs -f"
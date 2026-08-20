#!/usr/bin/env bash
# 生产环境构建并启动（HTTPS 版）。
# 要求：deploy/.env 已就绪（缺失则用 .env.example 生成），deploy/certs/ 下已有证书。
# 用法：bash deploy/deploy.prod.sh   （服务器上，项目根目录内执行）
set -euo pipefail

cd "$(dirname "$0")/.."          # 切到项目根目录

if [ ! -f deploy/.env ]; then
  cp deploy/.env.example deploy/.env
  echo "已生成 deploy/.env（默认配置），如需改域名请手动编辑。"
fi

if [ ! -f deploy/certs/fullchain.pem ] || [ ! -f deploy/certs/privkey.pem ]; then
  echo "错误：缺少证书 deploy/certs/fullchain.pem 或 privkey.pem。"
  echo "请先申请阿里云免费 SSL 证书并上传（见 DEPLOYMENT.md 第 8 节）。"
  exit 1
fi

echo "==> 构建镜像（首次较慢）"
docker compose --env-file deploy/.env -f compose.prod.yaml build

echo "==> 拉起服务"
docker compose --env-file deploy/.env -f compose.prod.yaml up -d

echo "==> 状态："
docker compose --env-file deploy/.env -f compose.prod.yaml ps

echo "==> 快速自检："
curl -fsS https://localhost/health --insecure && echo " <- 后端健康" || echo "health 探测失败，请查看日志：docker compose logs backend"
echo "浏览器访问 https://<你的域名> 验证。"
echo "查看日志：docker compose --env-file deploy/.env -f compose.prod.yaml logs -f"
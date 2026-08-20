#!/usr/bin/env bash
# 服务器初始化：在全新 Ubuntu 22.04 / 24.04 上安装 Docker Engine + Compose 插件。
# 用法：sudo bash deploy/provision.sh
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "请用 sudo 执行：sudo bash $0"
  exit 1
fi

echo "==> 安装依赖"
apt-get update
apt-get install -y ca-certificates curl

echo "==> 添加 Docker 官方源"
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
cat > /etc/apt/sources.list.d/docker.list <<EOF
deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable
EOF

echo "==> 安装 Docker 与 Compose 插件"
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

systemctl enable --now docker

echo "==> 完成。校验："
docker --version
docker compose version
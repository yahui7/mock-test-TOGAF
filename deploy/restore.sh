#!/usr/bin/env bash
# 从备份恢复到 tomgaf_data 卷。覆盖现有数据，谨慎使用。
# 用法：sudo bash deploy/restore.sh /opt/backup/togaf_2026-08-20_000000.tar.gz
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "用法：sudo bash $0 <备份文件.tar.gz>"
  exit 1
fi

SRC="$1"
if [ ! -f "$SRC" ]; then
  echo "错误:找不到备份文件 $SRC"
  exit 1
fi

echo "==> 先停掉使用该卷的服务队列，避免并发写"
( cd "$(dirname "$0")/.." && docker compose --env-file deploy/.env -f compose.prod.yaml stop backend ) || true

echo "==> 清空旧卷并解压备份"
docker run --rm \
  -v togaf_data:/data \
  -v "$(dirname "$SRC")":/backup:ro \
  alpine sh -c "rm -rf /data/* /data/.[!.]* && tar xzf /backup/$(basename "$SRC") -C /data"

echo "==> 重启服务"
( cd "$(dirname "$0")/.." && docker compose --env-file deploy/.env -f compose.prod.yaml start backend frontend )

echo "==> 完成。请登录页面确认学习记录已恢复。"
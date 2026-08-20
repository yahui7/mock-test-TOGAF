#!/usr/bin/env bash
# 备份 SQLite 数据卷 togaf_data 到 /opt/backup/。建议配合 ECS 磁盘快照双保险。
# 用法：sudo bash deploy/backup.sh
set -euo pipefail

cd "$(dirname "$0")/.."          # 切到项目根目录（with compose files）

STAMP=$(date +%F_%H%M%S)
BACKUP_DIR=/opt/backup
mkdir -p "$BACKUP_DIR"

echo "==> 备份引导：先让后端落盘 WAL"
docker compose --env-file deploy/.env -f compose.prod.yaml exec -T backend python -m sqlite3 /data/togaf.db "PRAGMA wal_checkpoint(TRUNCATE);" 2>/dev/null || true

echo "==> 打包卷 togaf_data"
docker run --rm \
  -v togaf_data:/data \
  -v "$BACKUP_DIR":/backup \
  alpine sh -c "cd /data && tar czf /backup/togaf_${STAMP}.tar.gz ."

echo "==> 完成：$BACKUP_DIR/togaf_${STAMP}.tar.gz"
echo "  ls -lh $BACKUP_DIR"
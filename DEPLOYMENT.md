# 部署到阿里云 ECS（Docker Compose + 域名 HTTPS）

> 适用于在**国内地域（杭州/上海等）** 的阿里云 ECS 上部署本 TOGAF 学习平台。
> 需求：单机 Docker Compose，前端 Nginx 提供静态文件并反向代理 `/api/`，后端 FastAPI + SQLite（数据卷持久化），公网走 **域名 + HTTPS**。
>
> 本目录 `deploy/` 内的脚本与配置即为本方案的可执行版本，文档只负责讲清每一步做什么。

---

## 1. 架构总览

```
用户浏览器 ── https://<域名> (443/80)
      │
      ▼
Docker Compose（单台 ECS）
 ├─ frontend 容器：Nginx
 │    ├─ 静态文件（React 构建产物）  /
 │    └─ 反向代理                    /api/  → backend:8001
 │    └─ SSL 终止（证书来自阿里云数字证书管理服务）
 └─ backend 容器：uvicorn (FastAPI)
      └─ SQLite  → 数据卷 togaf_data（/data/togaf.db，可跨容器生命周期持久化）
```

- 前端与后端**同源**（都经由 Nginx 的 `/api/`），浏览器不涉及跨域，CORS 只是兜底配置。
- 题库 `questions.json` 已打进后端镜像，**启动时自动建库导题**（按题目 ID 增量，幂等），无需手动初始化。

## 2. 三个上线阶段（推荐节奏）

| 阶段 | 做什么 | 用时 | 访问方式 |
|---|---|---|---|
| **P1 先跑起来** | 开通 ECS、装 Docker、上传代码、原先的 `compose.yaml` 起服务 | 半天 | `http://<ECS公网IP>:8080` |
| **P2 备案准备** | 阿里云控制台并行进行：注册域名 → ICP 备案 → 申请免费 SSL 证书 | 1~4 周（备案等待期） | 仍用 P1 的 IP:8080，平台可正常使用 |
| **P3 正式 HTTPS** | 上传证书 → 切 `compose.prod.yaml` → 解析域名 → `https://<域名>` | 0.5 天 | `https://<域名>`（80 自动跳 443） |

> P2 备案期间平台照常可用，属于并行推进，不影响学习使用。

## 3. ECS 选型与购买

在阿里云控制台按以下规格选购（也适用“轻量应用服务器”）：

| 项 | 建议 | 说明 |
|---|---|---|
| 地域（Region） | 杭州 / 上海 / 北京 等 | 国内地域公共访问需备案 |
| 实例规格 | 2 vCPU / 4 GB | 轻量应用应用 2C2G/2C4G 套餐亦可 |
| 镜像 | Ubuntu 22.04 LTS | 与 `deploy/provision.sh` 匹配 |
| 系统盘 | 40 GB ESSD | 足够 |
| 公网带宽 | 固定带宽 5 Mbps | 或按使用量计费 |
| 费用参考 | ≈ ¥80~150/月（含带宽） | 规格越高越贵 |

**安全组（入方向）放行：**

- `22/tcp` SSH（建议来源限为你的出口 IP）
- `80/tcp`、`443/tcp`（P3 后使用）

获取 ECS 公网 IP，并记好登录账号（Ubuntu 一般为 `root`）。

## 4. 服务器环境初始化（P1/P3 都要）

SSH 登录后：

```bash
sudo bash deploy/provision.sh
```

脚本会安装 Docker Engine + Compose 插件并校验版本。也可手动或参考脚本内容执行。

## 5. 把代码上传到服务器（两种方式）

**方式 A：Git 仓库（推荐，方便升级）**

把项目推送到 Gitee / 阿里云云效 / GitHub，然后：

```bash
cd /opt
git clone <你的仓库地址> togaf-platform
cd togaf-platform
```

**方式 B：本机打包上传（当前还未建远程仓库时）**

在 Windows 上（注意用 tar，避免 scp 丢符号链接；脚本需统 LF 行尾）：

```powershell
cd "C:\Users\Yahoo\Desktop\Yahui\AI Applictions\apps\mock_test_TOGAF\mock-test-web-TOGAF"
tar --exclude=frontend/node_modules --exclude=frontend/dist --exclude=backend/.venv -czf togaf.zip .
scp togaf.zip root@<ECS公网IP>:/opt/
```

服务器上解压：

```bash
cd /opt && mkdir -p togaf-platform && tar xzf togaf.zip -C togaf-platform && cd togaf-platform
```

> `.gitignore` 已排除 `deploy/.env` 与 `deploy/certs/`，证书密钥和实际域名配置不会误传。

## 6. P1：先用 IP + 端口快速上线

```bash
# 在项目根目录
docker compose up --build -d
docker compose ps          # 两个容器 Up，backend healthy
```

自检后浏览器访问 `http://<ECS公网IP>:8080`：

```bash
curl http://localhost:8080/api/docs >/dev/null && echo OK
curl http://localhost:8080/health        # 后端健康接口
```

> 说明：P1 用项目自带的 `compose.yaml`（8080→容器 80，本地开发无损）。P3 再切生产配置，两者是独立文件，互不影响。

## 7. 数据持久化与备份（重要）

SQLite 数据在 Docker 命名卷 `togaf_data` 内，重建/升级容器不会丢失。

**备份**（到 `/opt/backup/`）：

```bash
sudo bash deploy/backup.sh
```

**恢复**：

```bash
sudo bash deploy/restore.sh /opt/backup/togaf_<时间戳>.tar.gz
```

**建议双保险**：在阿里云控制台为 ECS 做**磁盘快照**（每日/每周自动），批量容灾更省心。

## 8. P2→P3：域名 + HTTPS（核心步骤，按序执行）

### 8.1 注册域名（阿里云 → 域名）
- 购买或已有域名，确认未备案。

### 8.2 ICP 备案（国内地域必需）
- 阿里云 App / 控制台「ICP 备案」入口发起备案，会做**真实性核验**（法人/个人身份、人脸核验、幕布照等）。
- 需准备好：身份证/营业执照、服务器纯内地、域名。
- 备案通过后 EA 会短信通知，域名才能正常绑定公网访问。等待期（1~4 周）内 P1 的平台照常可用，不会停。

### 8.3 申请免费 SSL 证书
- 阿里云控制台 →「数字证书管理服务」→ **免费证书** → 申请（DV 证书，1 年期）。
- 证书校验方式选 **DNS 验证**：按提示在你域名的解析记录里加一条 TXT 记录，等待签发（几分钟~几小时）。

### 8.4 下载并上传证书
- 证书签发后，在证书详情里**下载 → 选择「Nginx」格式**，得到两个文件，重命名：
  - 证书链 + 域名证书 → `fullchain.pem`
  - 私钥 → `privkey.pem`
- 上传到服务器 `deploy/certs/` 目录（该目录被 gitignore，不会误提交）：

```bash
mkdir -p deploy/certs
# 用 scp 或控制台上传两个文件到此目录
```

> ⚠️ Nginx 对证书格式敏感：`fullchain.pem` 必须包含**完整证书链**（域名证书 + 中间证书，通常阿里云下载包里的 `.pem` 已含链）；私钥与证书需一一对应，否则 Nginx 会拒绝启动。

### 8.5 配置生产环境变量并启动

编辑 `deploy/.env`（从 `deploy/.env.example` 复制），填入真实域名：

```bash
cp deploy/.env.example deploy/.env
vi deploy/.env        # DOMAIN、CORS_ORIGINS 改成你的域名
```

启动生产版（`compose.prod.yaml`：Nginx 终止 SSL，80→443 强制跳转）：

```bash
bash deploy/deploy.prod.sh
```

### 8.6 域名解析
- 阿里云 → 域名 → 解析设置 → 添加 **A 记录**：`@`（及可选 `www`）→ ECS 公网 IP。
- 生效后浏览器访问 `https://<域名>`，即可用 HTTPS 进入平台。

### 8.7 自检清单

```bash
curl -f https://<域名>/health          # 后端健康
curl -I https://<域名>/api/docs        # API 文档
# 浏览器确认：地址栏小锁，80 访问会自动跳到 443
```

## 9. 日常维护

| 场景 | 操作 | 是否丢数据 |
|---|---|---|
| 更新题库 | 重新生成 `backend/app/data/questions.json` → `docker compose build backend && docker compose up -d backend` | 否（按 ID 增量导入） |
| 升级代码 | `git pull`（或重新上传）→ 在 P3 环境 `bash deploy/deploy.prod.sh` | 否 |
| 查看日志 | `docker compose --env-file deploy/.env -f compose.prod.yaml logs -f` | — |
| 回滚 | 切回上一版镜像 tag / 恢复磁盘快照 | 取决于快照 |
| 数据备份 | `sudo bash deploy/backup.sh`（建议配合每日快照） | — |

## 10. 安全加固建议（P3 上线后）

1. **SSH**：禁用密码登录，使用密钥；编辑 `/etc/ssh/sshd_config`：
   ```
   PermitRootLogin prohibit-password
   PasswordAuthentication no
   ```
   `sudo systemctl restart sshd`。**先确认密钥可登录再重启，避免被锁。**
2. **防火墙**（与安全组双层）：
   ```bash
   sudo ufw allow 22,80,443 && sudo ufw enable
   ```
3. 定期 `sudo apt upgrade`、`docker` 镜像重建更新依赖。
4. 控制台开启**云监控**（CPU/内存/带宽告警）与**磁盘快照**。
5. 域名解析可加 `www` 记录并在 Nginx 中统一跳主域名。

## 11. 常见问题排查

| 症状 | 排查方向 |
|---|---|
| 打不开 8080 | 安全组是否放行 8080/80/443；`docker compose ps` 状态；`docker compose logs` 看报错 |
| `curl http://IP/health` 失败 | 是否已起 backend；健康检测无输出=失败 |
| Nginx 起不来 | 查看 certs 文件名是否与 `compose.prod.yaml` 一致；私钥/证书是否匹配；证书链是否完整 |
| HTTPS 页面 "不安全"/证书异常 | 域名解析是否已生效；证书是否含中间链；证书与域名是否匹配 |
| 备案通过前访问被拦截 | 备案未完成前域名解析到内地 IP 会被阻断，属正常，P1 IP:8080 不受影响 |
| 忘记密码/被锁 | 控制台「重置实例密码」，或安全组临时放行你的 IP 用旧会话恢复 |

## 12. 涉及文件地图

```
compose.yaml           # 本地/开发/P1 启动（8080）
compose.prod.yaml      # 生产 HTTPS 启动（80+443，SSL 终止）
deploy/
 ├─ .env.example       # 生产环境变量模板（DOMAIN、CORS）→ 拷贝为 .env
 ├─ nginx.prod.conf    # 生产 Nginx：443 SSL + 80 跳转 + /api/ 反代
 ├─ provision.sh       # 服务器装 Docker（Ubuntu）
 ├─ deploy.prod.sh     # 生产构建并启动（校验证书）
 ├─ backup.sh          # 备份数据卷 → /opt/backup
 └─ restore.sh         # 从备份恢复数据卷
```
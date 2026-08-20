# TOGAF 学习与模拟考试平台

一个面向 TOGAF Enterprise Architecture 学习者的本地单用户 Web 应用，参考 `mock-test-ACPLLM` 的前后端分离架构实现。

> 题目来自工作区根目录的 5 份 TOGAF 模拟题 Markdown。材料为原创学习内容，不是 The Open Group 官方题库；题量、时长和建议分数均用于本地自测，正式考试规则请以官方说明为准。

## 题库与功能

- 480 道题自动导入：Foundation 400 题、Practitioner 80 题
- 20 套模拟题：Foundation 10×40 题，Practitioner 10×8 题
- 支持原始模拟题、课程覆盖版 A/B 和追加 Combined C/D 三种题库格式
- Practitioner 排序题保留最佳、次优、再次和最差的完整参考顺序
- 3 套 Practitioner 90 分钟开放式情景测试，支持完成标记、交卷后自评和详细参考答案
- Practitioner 场景随练习、考试与复盘完整展示
- 顺序、未做题、随机题、错题及掌握状态专项练习
- 即时答案与解析、收藏、错题本和学习统计
- 模考倒计时、到时自动交卷、答题卡、标记与自动保存
- 总分、建议目标对照和逐题复盘
- SQLite 持久化、FastAPI API、React 响应式界面
- Docker Compose + Nginx 一键部署

## Docker 启动

```bash
docker compose up --build -d
```

- Web：<http://localhost:8080>
- API 文档：<http://localhost:8080/api/docs>

数据库保存在 Docker Volume `togaf_data` 中。

## 本地开发

后端：

```bash
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/import_markdown.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

前端：

```bash
cd frontend
npm install
npm run dev
```

本地开发地址：

- Web：<http://127.0.0.1:5174>
- API：<http://127.0.0.1:8001>
- API 文档：<http://127.0.0.1:8001/api/docs>

## 更新题库

编辑工作区根目录的任一题库文件后执行：

- `TOGAF_Combined_模拟题.md`
- `TOGAF_课程资料覆盖_新增模拟题.md`
- `TOGAF_课程资料覆盖_追加Combined模拟题_C-D.md`
- `TOGAF_Foundation_新增3套完整测试题.md`
- `TOGAF_Practitioner_新增3套90分钟情景测试题.md`

```bash
cd mock-test-web-TOGAF/backend
python scripts/import_markdown.py
```

导入程序会校验 20 套试卷、480 道题，以及选择题/开放题对应的答案资料，然后生成 `backend/app/data/questions.json`。应用启动时按题目 ID 增量更新 SQLite，不清除既有学习记录。

## 验证

```bash
cd backend
pytest

cd ../frontend
npm run build
```

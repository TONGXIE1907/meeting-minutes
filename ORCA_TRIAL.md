# Orca 试运行评审记录

## 项目结构与入口

这是一个单机运行的会议纪要生成 Web 应用，技术栈为 FastAPI + Jinja2 模板 + 原生前端，无数据库、无认证。

- `app.py`：主应用与唯一入口，`python app.py` 时由 `uvicorn.run(app, host="127.0.0.1", port=8080)` 启动服务。注册了 `/`（上传页）、`/upload`（AJAX 上传，返回 task_id 并挂后台任务）、`/progress/{task_id}`（轮询进度）、`/result/{task_id}`、`/history`、`/view/{filename}`、`/download/{filename}`、`/health` 等路由。
- `engine.py`：AI 生成环节。`generate_minutes(transcript, timeout=300)` 把提示词写入临时文件，再通过 `claude -p` 子进程生成 Markdown；`save_output()` 负责把结果写到 `output/` 并返回文件名。
- 处理链路：`app.py` 的后台任务 `process_file_background` 先按扩展名分流——音频走 `whisper_worker.transcribe_audio`（faster-whisper），文本走 `text_extractor.extract_text`（TXT/SRT）——再把转写文本交给 `engine.generate_minutes`，最后 `save_output` 落盘。
- 支撑文件：`prompt_template.py`（提示词）、`templates/`（index/result/history 三个页面）、`static/`（样式与 mermaid）、`requirements.txt`、`start.ps1`。任务状态以 JSON 形式存放在 `uploads/{task_id}_status.json`，生成结果存放在 `output/`。

## 三条最值得做的改进

1. **上传与任务隔离**：`/upload` 用原始文件名直接落到 `uploads/`，同名上传会互相覆盖，且文件读入内存后再写盘（上限 500MB）。建议按 `task_id` 建独立目录、流式写入并校验真实大小；后台任务状态在进程重启后会丢失，可考虑落盘队列或启动时清理残留任务。
2. **文件访问路径校验**：`/view` 与 `/download` 用 `str(file_path).startswith(str(output_dir))` 判断越界，前缀匹配可被同前缀的兄弟目录绕过。建议改用 `Path.resolve()` 后配合 `is_relative_to()`，并把 `download` 的错误分支改为标准 404 而不是 200 JSON。
3. **生成环节的健壮性**：`engine.generate_minutes` 硬编码 `claude -p`、固定 300s 超时、无重试、无模型/工具权限约束，出错只透传 stderr。建议把 CLI 命令与超时参数化（环境变量/配置）、对超时与空输出做一次重试、对超长转写做分块或截断，并返回可读的错误分类。

（次要）仓库缺少任何自动化测试，且 README 提到的 `start.bat` 并不存在，文档与实际文件不一致。

## 验证信息

2026-12-31，链路 Orca→Codex→magpie→SenseNova 6.9 Flash

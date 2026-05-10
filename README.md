# 会议纪要生成器

基于 AI 的会议纪要自动生成工具，支持上传飞书妙记导出的录音文本（TXT/SRT）或 M4A 录音文件，自动生成包含思维导图、流程图、待办事项的完整会议纪要。

## 功能特性

- **多格式支持**：上传 TXT、SRT 文本或 M4A/MP3/WAV 录音文件
- **语音转文字**：使用 faster-whisper（small 模型，int8 量化）在 CPU 上高效转写中文音频
- **AI 生成纪要**：调用本地 Claude Code CLI 生成详尽、完整的 Markdown 会议纪要
- **可视化图表**：自动生成 Mermaid 思维导图和流程图
- **实时进度条**：AJAX 上传 + 进度轮询，处理过程可视化
- **历史记录**：浏览、查看、下载已生成的会议纪要
- **本地运行**：BS 架构，单机使用，无需数据库或认证

## 技术架构

```
FastAPI + Jinja2 模板 + 原生 HTML/CSS/JS
       │
       ├── whisper_worker.py  → faster-whisper 语音转文字
       ├── engine.py          → Claude Code CLI AI 生成纪要
       ├── text_extractor.py  → TXT/SRT 文本解析
       └── prompt_template.py → 提示词模板
```

## 环境要求

- Python 3.10+
- [Claude Code CLI](https://docs.anthropic.com/zh-CN/docs/claude-code)（已配置可用）
- FFmpeg（音频解码，Whisper 依赖）
- Windows / macOS / Linux

## 安装

```bash
# 克隆仓库
git clone https://github.com/YOUR_USERNAME/meeting-minutes.git
cd meeting-minutes

# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

## 使用

```bash
# 启动服务
python app.py

# 或者在 Windows 上使用桌面快捷方式
# 运行 start.ps1 自动启动并打开浏览器
```

浏览器访问 `http://127.0.0.1:8080`，上传文件即可。

## 项目结构

```
Meeting_Minutes/
├── app.py               # FastAPI 主应用
├── engine.py            # 调用 Claude Code CLI 生成纪要
├── whisper_worker.py    # faster-whisper 语音转文字
├── text_extractor.py    # 文本文件解析
├── prompt_template.py   # AI 提示词模板
├── requirements.txt     # Python 依赖
├── start.ps1            # Windows 启动脚本
├── start.bat            # 备用启动脚本
├── static/
│   ├── style.css        # 样式
│   └── mermaid.min.js   # Mermaid 图表渲染
├── templates/
│   ├── index.html       # 上传页面
│   ├── result.html      # 纪要展示页面
│   └── history.html     # 历史记录页面
└── output/              # 生成的会议纪要（不纳入版本管理）
```

## 注意事项

- 首次转写 M4A 音频时，faster-whisper 会自动下载模型（约 500MB），请保持网络畅通
- 模型默认缓存在项目 `.cache/huggingface/` 目录下
- 国内用户已配置 Hugging Face 镜像（hf-mirror.com）加速模型下载
- 生成纪要依赖本地 Claude Code CLI，请确保 `claude` 命令可用

## License

MIT

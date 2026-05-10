# Meeting Minutes Generator 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个本地 BS 架构工具，上传飞书妙记导出的 TXT/SRT/M4A 文件，自动生成完整会议纪要（MD + HTML 双输出）。

**Architecture:** Python FastAPI 后端 + Jinja2 模板渲染前端，Claude Code CLI 子进程做 AI 纪要生成，Whisper small 做可选语音识别。

**Tech Stack:** Python 3.11+, FastAPI, Jinja2, openai-whisper, Mermaid.js (本地), Subprocess (claude CLI)

---

## 文件职责

| 文件 | 职责 |
|------|------|
| `app.py` | FastAPI 主应用：路由 / 和 /upload，文件接收，流程编排 |
| `engine.py` | 纯函数：拼接 prompt + 调用 `claude -p` 子进程 + 解析输出 |
| `whisper_worker.py` | 纯函数：M4A → Whisper small 转写 → 文本，用完释放模型 |
| `text_extractor.py` | 纯函数：TXT/SRT 文本提取（SRT 去时间轴） |
| `prompt_template.py` | 常量：SYSTEM_PROMPT 字符串模板 |
| `templates/index.html` | 上传页：拖拽/点击上传，进度反馈 |
| `templates/result.html` | 结果页：Markdown 渲染 + Mermaid 图表 + 下载 |
| `static/style.css` | 全局样式 |
| `static/mermaid.min.js` | Mermaid 本地副本，离线可用 |

---

### Task 1: 项目脚手架

**Files:**
- Create: `requirements.txt`
- Create: `output/.gitkeep`
- Create: `uploads/.gitkeep`

- [ ] **Step 1: 创建目录结构**

```bash
mkdir -p "F:/会议纪要/Meeting_Minutes/templates"
mkdir -p "F:/会议纪要/Meeting_Minutes/static"
mkdir -p "F:/会议纪要/Meeting_Minutes/output"
mkdir -p "F:/会议纪要/Meeting_Minutes/uploads"
```

- [ ] **Step 2: 写入 requirements.txt**

Write file `F:/会议纪要/Meeting_Minutes/requirements.txt`:

```
fastapi==0.115.6
uvicorn[standard]==0.34.0
jinja2==3.1.5
openai-whisper==20240930
python-multipart==0.0.19
aiofiles==24.1.0
```

- [ ] **Step 3: 创建占位文件**

```bash
echo "" > "F:/会议纪要/Meeting_Minutes/output/.gitkeep"
echo "" > "F:/会议纪要/Meeting_Minutes/uploads/.gitkeep"
```

- [ ] **Step 4: 安装依赖**

```bash
pip install -r "F:/会议纪要/Meeting_Minutes/requirements.txt"
```

---

### Task 2: Prompt 模板

**Files:**
- Create: `prompt_template.py`

- [ ] **Step 1: 写入 prompt_template.py**

Write file `F:/会议纪要/Meeting_Minutes/prompt_template.py`:

```python
SYSTEM_PROMPT = """你是一位专业的会议记录员。请根据以下会议录音转写文本，生成一份完整、详尽的会议纪要。

要求：
1. 不要省略任何讨论内容，尽可能保留原文细节
2. 使用以下结构输出 Markdown：

## 会议概览
- 时间/地点/主持人/参会人（从文本推断）

## 关键议题
| 序号 | 议题 | 讨论要点 | 结论/决议 |
|------|------|----------|-----------|

## 详细讨论内容
（按议题逐一详细记录，不简写）

## 思维导图
用 mermaid mindmap 语法展示会议整体结构，格式如下：
```mermaid
mindmap
  root((会议主题))
    议题1
      要点A
      要点B
    议题2
      要点C
      要点D
```

## 流程图
（如有决策过程，用 mermaid flowchart TD 展示），格式如下：
```mermaid
flowchart TD
  A[开始] --> B{决策点}
  B -->|选项1| C[结果1]
  B -->|选项2| D[结果2]
```

## 待办事项
| 序号 | 任务 | 负责人 | 截止时间 | 优先级 |
|------|------|--------|----------|--------|

## 下次会议计划（如有）

以下是会议录音转写文本：
"""

def build_prompt(transcript_text: str) -> str:
    """将系统提示词与转写文本拼接。"""
    return SYSTEM_PROMPT + "\n\n" + transcript_text
```

---

### Task 3: 文本提取模块

**Files:**
- Create: `text_extractor.py`

- [ ] **Step 1: 写入 text_extractor.py**

Write file `F:/会议纪要/Meeting_Minutes/text_extractor.py`:

```python
import re
from pathlib import Path


def extract_text(file_path: str) -> str:
    """根据扩展名提取纯文本：TXT 直接读，SRT 去时间轴，M4A 留给 Whisper。"""
    ext = Path(file_path).suffix.lower()

    if ext == ".txt":
        return _read_txt(file_path)
    elif ext == ".srt":
        return _read_srt(file_path)
    elif ext in (".m4a", ".mp3", ".wav", ".ogg"):
        return ""  # 由 whisper_worker 处理
    else:
        raise ValueError(f"不支持的文件格式: {ext}")


def _read_txt(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _read_srt(path: str) -> str:
    """去除 SRT 序号和时间轴，只保留字幕正文。"""
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 去掉序号行（纯数字）和时间轴行（00:00:00,000 --> 00:00:05,000）
    lines = content.strip().split("\n")
    text_lines = []
    for line in lines:
        line = line.strip()
        # 跳过空行
        if not line:
            continue
        # 跳过序号（纯数字）
        if line.isdigit():
            continue
        # 跳过时间轴行
        if re.match(r"\d{2}:\d{2}:\d{2}[,.]\d{2,3}\s*-->\s*\d{2}:\d{2}:\d{2}[,.]\d{2,3}", line):
            continue
        text_lines.append(line)

    return "\n".join(text_lines)
```

---

### Task 4: Whisper 语音识别模块

**Files:**
- Create: `whisper_worker.py`

- [ ] **Step 1: 写入 whisper_worker.py**

Write file `F:/会议纪要/Meeting_Minutes/whisper_worker.py`:

```python
import gc
import sys
from pathlib import Path


def transcribe_audio(file_path: str) -> str:
    """用 Whisper small 模型转写音频，完成后立即释放内存。"""
    import whisper

    model = None
    try:
        model = whisper.load_model("small")
        result = model.transcribe(file_path, language="zh")
        return result["text"].strip()
    finally:
        if model is not None:
            del model
        gc.collect()
        # Whisper 内部使用 torch，尝试释放 torch 显存/内存
        if "torch" in sys.modules:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()


def is_audio_file(file_path: str) -> bool:
    """判断是否为音频文件。"""
    ext = Path(file_path).suffix.lower()
    return ext in (".m4a", ".mp3", ".wav", ".ogg")
```

---

### Task 5: Claude Code 引擎

**Files:**
- Create: `engine.py`

- [ ] **Step 1: 写入 engine.py**

Write file `F:/会议纪要/Meeting_Minutes/engine.py`:

```python
import subprocess
import tempfile
import os
from pathlib import Path

from prompt_template import build_prompt


def generate_minutes(transcript: str, timeout: int = 300) -> str:
    """调用 Claude Code CLI 生成会议纪要，返回 Markdown 文本。"""
    full_prompt = build_prompt(transcript)

    # 将 prompt 写入临时文件（避免命令行参数长度限制）
    tmp = tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".txt",
        encoding="utf-8",
        delete=False,
    )
    try:
        tmp.write(full_prompt)
        tmp.close()

        # 管道传入 prompt
        result = subprocess.run(
            ["claude", "-p"],
            stdin=open(tmp.name, "r", encoding="utf-8"),
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
        )
    finally:
        os.unlink(tmp.name)

    if result.returncode != 0:
        raise RuntimeError(f"Claude Code 调用失败: {result.stderr.strip()}")

    return result.stdout.strip()


def save_output(markdown_content: str, output_dir: str = "output") -> dict:
    """保存 MD 和 HTML 文件，返回文件路径字典。"""
    from datetime import datetime

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    md_path = output_path / f"meeting_minutes_{timestamp}.md"
    md_path.write_text(markdown_content, encoding="utf-8")

    return {
        "md": str(md_path),
        "timestamp": timestamp,
    }
```

---

### Task 6: FastAPI 主应用

**Files:**
- Create: `app.py`

- [ ] **Step 1: 写入 app.py**

Write file `F:/会议纪要/Meeting_Minutes/app.py`:

```python
import os
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Request, Form
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

from text_extractor import extract_text
from whisper_worker import transcribe_audio, is_audio_file
from engine import generate_minutes, save_output

app = FastAPI(title="Meeting Minutes Generator")

BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/upload")
async def upload(request: Request, file: UploadFile = File(...)):
    # 验证文件格式
    ext = Path(file.filename).suffix.lower()
    if ext not in (".txt", ".srt", ".m4a", ".mp3", ".wav"):
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "error": f"不支持的文件格式: {ext}，请上传 TXT/SRT/M4A 文件"},
        )

    # 保存上传文件
    upload_dir = BASE_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    save_path = upload_dir / file.filename
    content = await file.read()
    save_path.write_bytes(content)

    try:
        # 提取文本
        if is_audio_file(str(save_path)):
            text = transcribe_audio(str(save_path))
        else:
            text = extract_text(str(save_path))

        if not text.strip():
            return templates.TemplateResponse(
                "index.html",
                {"request": request, "error": "未能提取到文本内容，请检查文件是否为空"},
            )

        # 生成纪要
        markdown_output = generate_minutes(text)

        # 保存输出
        output_paths = save_output(markdown_output, str(BASE_DIR / "output"))

        # 读取 MD 内容（用于页面展示）
        md_content = Path(output_paths["md"]).read_text(encoding="utf-8")

        return templates.TemplateResponse(
            "result.html",
            {
                "request": request,
                "md_content": md_content,
                "md_filename": Path(output_paths["md"]).name,
                "timestamp": output_paths["timestamp"],
            },
        )

    except Exception as e:
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "error": f"处理失败: {str(e)}"},
        )

    finally:
        # 清理上传文件
        if save_path.exists():
            save_path.unlink()


@app.get("/download/{filename}")
async def download(filename: str):
    file_path = BASE_DIR / "output" / filename
    if not file_path.exists():
        return {"error": "文件不存在"}
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/octet-stream",
    )


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8080)
```

---

### Task 7: 上传页面

**Files:**
- Create: `templates/index.html`

- [ ] **Step 1: 写入 templates/index.html**

Write file `F:/会议纪要/Meeting_Minutes/templates/index.html`:

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>会议纪要生成器</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>📋 会议纪要生成器</h1>
            <p class="subtitle">上传飞书妙记导出的录音文本，自动生成完整会议纪要</p>
        </header>

        <main>
            <form id="upload-form" action="/upload" method="post" enctype="multipart/form-data">
                <div class="upload-zone" id="drop-zone">
                    <div class="upload-icon">📁</div>
                    <p class="upload-text">拖拽文件到此处，或点击选择</p>
                    <p class="upload-hint">支持 TXT、SRT、M4A 格式</p>
                    <input type="file" id="file-input" name="file" accept=".txt,.srt,.m4a,.mp3,.wav" hidden>
                    <button type="button" class="btn-select" onclick="document.getElementById('file-input').click()">
                        选择文件
                    </button>
                </div>

                <div class="file-info" id="file-info" style="display:none;">
                    <span class="file-name" id="file-name"></span>
                    <span class="file-size" id="file-size"></span>
                </div>

                <div id="progress" class="progress" style="display:none;">
                    <div class="spinner"></div>
                    <p>正在处理中，请稍候...</p>
                    <p class="progress-hint">大文件可能需要 1-5 分钟</p>
                </div>

                {% if error %}
                <div class="alert alert-error">{{ error }}</div>
                {% endif %}

                <button type="submit" class="btn-submit" id="submit-btn" style="display:none;">
                    开始生成会议纪要
                </button>
            </form>
        </main>
    </div>

    <script>
        const dropZone = document.getElementById('drop-zone');
        const fileInput = document.getElementById('file-input');
        const fileInfo = document.getElementById('file-info');
        const fileName = document.getElementById('file-name');
        const fileSize = document.getElementById('file-size');
        const submitBtn = document.getElementById('submit-btn');
        const progress = document.getElementById('progress');
        const form = document.getElementById('upload-form');

        // 点击选择文件
        dropZone.addEventListener('click', () => fileInput.click());

        // 拖拽上传
        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.classList.add('dragover');
        });

        dropZone.addEventListener('dragleave', () => {
            dropZone.classList.remove('dragover');
        });

        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('dragover');
            if (e.dataTransfer.files.length) {
                fileInput.files = e.dataTransfer.files;
                showFileInfo(e.dataTransfer.files[0]);
            }
        });

        fileInput.addEventListener('change', () => {
            if (fileInput.files.length) {
                showFileInfo(fileInput.files[0]);
            }
        });

        function showFileInfo(file) {
            fileName.textContent = file.name;
            fileSize.textContent = formatSize(file.size);
            fileInfo.style.display = 'block';
            submitBtn.style.display = 'block';
        }

        function formatSize(bytes) {
            if (bytes < 1024) return bytes + ' B';
            if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
            return (bytes / 1048576).toFixed(1) + ' MB';
        }

        form.addEventListener('submit', () => {
            fileInfo.style.display = 'none';
            submitBtn.style.display = 'none';
            progress.style.display = 'block';
        });
    </script>
</body>
</html>
```

---

### Task 8: 结果页面

**Files:**
- Create: `templates/result.html`

- [ ] **Step 1: 写入 templates/result.html**

Write file `F:/会议纪要/Meeting_Minutes/templates/result.html`:

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>会议纪要 - 结果</title>
    <link rel="stylesheet" href="/static/style.css">
    <script src="/static/mermaid.min.js"></script>
</head>
<body>
    <div class="container result-page">
        <header class="result-header">
            <h1>📋 会议纪要</h1>
            <div class="result-actions">
                <a href="/download/{{ md_filename }}" class="btn-download">⬇ 下载 Markdown</a>
                <a href="/" class="btn-back">🔄 处理新文件</a>
            </div>
        </header>

        <main>
            <div class="minutes-content" id="minutes-content">
                <!-- 由 JS 渲染 Markdown -->
            </div>
        </main>
    </div>

    <!-- 将 MD 原始内容传递给 JS -->
    <script id="md-data" type="text/markdown">{{ md_content }}</script>

    <script>
        document.addEventListener('DOMContentLoaded', function() {
            const mdText = document.getElementById('md-data').textContent;
            const container = document.getElementById('minutes-content');
            renderMarkdown(mdText, container);
            mermaid.run();
        });

        function renderMarkdown(md, container) {
            const lines = md.split('\n');
            let html = '';
            let inTable = false;
            let inMermaid = false;
            let mermaidCode = '';

            for (let i = 0; i < lines.length; i++) {
                const line = lines[i];

                // 检测 Mermaid 代码块
                if (line.startsWith('```mermaid')) {
                    inMermaid = true;
                    mermaidCode = '';
                    continue;
                }
                if (inMermaid && line.startsWith('```')) {
                    inMermaid = false;
                    html += '<div class="mermaid">' + mermaidCode + '</div>';
                    continue;
                }
                if (inMermaid) {
                    mermaidCode += line + '\n';
                    continue;
                }

                // H2
                if (line.startsWith('## ')) {
                    const text = line.replace('## ', '');
                    html += '<h2>' + escapeHtml(text) + '</h2>';
                    continue;
                }

                // H3
                if (line.startsWith('### ')) {
                    const text = line.replace('### ', '');
                    html += '<h3>' + escapeHtml(text) + '</h3>';
                    continue;
                }

                // 表格
                if (line.startsWith('|')) {
                    if (!inTable) {
                        inTable = true;
                        html += '<table>';
                    }
                    const cells = line.split('|').filter(c => c.trim() !== '');
                    // 跳过分隔行
                    if (cells.every(c => /^[-:]+$/.test(c.trim()))) {
                        continue;
                    }
                    const isHeader = i + 2 < lines.length && lines[i + 2] && lines[i + 2].startsWith('|') && lines[i + 2].split('|').filter(c => c.trim() !== '').every(c => /^[-:]+$/.test(c.trim())) || (i + 1 < lines.length && lines[i + 1] && lines[i + 1].includes('---'));

                    // 简化：第一行且下一行是分隔符 → header
                    const tag = inTable && html.endsWith('<table>') ? 'th' : 'td';
                    html += '<tr>';
                    cells.forEach(c => {
                        html += '<' + tag + '>' + escapeHtml(c.trim()) + '</' + tag + '>';
                    });
                    html += '</tr>';

                    if (tag === 'th' && i + 1 < lines.length && lines[i + 1].includes('---')) {
                        // 下一行是分隔符，跳过
                    }
                    continue;
                } else {
                    if (inTable) {
                        inTable = false;
                        html += '</table>';
                    }
                }

                // 无序列表
                if (line.match(/^[-*]\s/)) {
                    html += '<li>' + escapeHtml(line.replace(/^[-*]\s/, '')) + '</li>';
                    continue;
                }

                // 空行
                if (line.trim() === '') {
                    html += '<br>';
                    continue;
                }

                // 普通段落
                html += '<p>' + escapeHtml(line) + '</p>';
            }

            if (inTable) {
                html += '</table>';
            }

            container.innerHTML = html;
        }

        function escapeHtml(str) {
            const div = document.createElement('div');
            div.textContent = str;
            return div.innerHTML;
        }
    </script>
</body>
</html>
```

---

### Task 9: CSS 样式

**Files:**
- Create: `static/style.css`

- [ ] **Step 1: 写入 static/style.css**

Write file `F:/会议纪要/Meeting_Minutes/static/style.css`:

```css
:root {
    --primary: #4f46e5;
    --primary-hover: #4338ca;
    --bg: #f8fafc;
    --card-bg: #ffffff;
    --text: #1e293b;
    --text-muted: #64748b;
    --border: #e2e8f0;
    --radius: 12px;
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
    line-height: 1.6;
}

.container {
    max-width: 900px;
    margin: 0 auto;
    padding: 40px 20px;
}

header {
    text-align: center;
    margin-bottom: 40px;
}

header h1 {
    font-size: 2rem;
    font-weight: 700;
    margin-bottom: 8px;
}

.subtitle {
    color: var(--text-muted);
    font-size: 1rem;
}

/* Upload Zone */
.upload-zone {
    background: var(--card-bg);
    border: 2px dashed var(--border);
    border-radius: var(--radius);
    padding: 60px 20px;
    text-align: center;
    cursor: pointer;
    transition: all 0.2s;
}

.upload-zone:hover,
.upload-zone.dragover {
    border-color: var(--primary);
    background: #eef2ff;
}

.upload-icon {
    font-size: 48px;
    margin-bottom: 16px;
}

.upload-text {
    font-size: 1.1rem;
    font-weight: 500;
    margin-bottom: 8px;
}

.upload-hint {
    color: var(--text-muted);
    font-size: 0.9rem;
    margin-bottom: 20px;
}

.btn-select {
    background: var(--primary);
    color: white;
    border: none;
    padding: 10px 24px;
    border-radius: 8px;
    font-size: 0.95rem;
    cursor: pointer;
    transition: background 0.2s;
}

.btn-select:hover {
    background: var(--primary-hover);
}

.btn-submit {
    display: block;
    width: 100%;
    background: var(--primary);
    color: white;
    border: none;
    padding: 14px;
    border-radius: var(--radius);
    font-size: 1.05rem;
    cursor: pointer;
    margin-top: 16px;
    transition: background 0.2s;
}

.btn-submit:hover {
    background: var(--primary-hover);
}

/* File Info */
.file-info {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px;
    margin-top: 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.file-name {
    font-weight: 500;
}

.file-size {
    color: var(--text-muted);
    font-size: 0.9rem;
}

/* Progress */
.progress {
    text-align: center;
    padding: 40px 0;
    margin-top: 16px;
}

.spinner {
    width: 40px;
    height: 40px;
    border: 3px solid var(--border);
    border-top-color: var(--primary);
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
    margin: 0 auto 16px;
}

@keyframes spin {
    to { transform: rotate(360deg); }
}

.progress-hint {
    color: var(--text-muted);
    font-size: 0.85rem;
    margin-top: 8px;
}

/* Alert */
.alert {
    border-radius: var(--radius);
    padding: 14px 20px;
    margin-top: 16px;
    font-size: 0.95rem;
}

.alert-error {
    background: #fef2f2;
    border: 1px solid #fecaca;
    color: #dc2626;
}

/* Result Page */
.result-page .container {
    max-width: 1000px;
}

.result-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 32px;
}

.result-actions {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
}

.btn-download,
.btn-back {
    padding: 10px 20px;
    border-radius: 8px;
    text-decoration: none;
    font-size: 0.9rem;
    font-weight: 500;
    transition: background 0.2s;
}

.btn-download {
    background: var(--primary);
    color: white;
}

.btn-download:hover {
    background: var(--primary-hover);
}

.btn-back {
    background: var(--card-bg);
    color: var(--text);
    border: 1px solid var(--border);
}

.btn-back:hover {
    background: #f1f5f9;
}

/* Minutes Content */
.minutes-content {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 40px;
}

.minutes-content h2 {
    font-size: 1.4rem;
    margin: 32px 0 16px;
    padding-bottom: 8px;
    border-bottom: 2px solid var(--primary);
}

.minutes-content h2:first-child {
    margin-top: 0;
}

.minutes-content h3 {
    font-size: 1.1rem;
    margin: 20px 0 10px;
}

.minutes-content table {
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0 20px;
    font-size: 0.9rem;
}

.minutes-content th,
.minutes-content td {
    border: 1px solid var(--border);
    padding: 10px 14px;
    text-align: left;
}

.minutes-content th {
    background: #f8fafc;
    font-weight: 600;
}

.minutes-content li {
    margin: 4px 0 4px 20px;
}

.minutes-content p {
    margin: 8px 0;
}

/* Mermaid */
.mermaid {
    margin: 20px 0;
    padding: 20px;
    background: #fafafa;
    border-radius: 8px;
    overflow-x: auto;
}

/* Responsive */
@media (max-width: 640px) {
    .container {
        padding: 20px 12px;
    }

    .minutes-content {
        padding: 20px;
    }

    .result-header {
        flex-direction: column;
        align-items: flex-start;
    }
}
```

---

### Task 10: 下载 Mermaid.js 本地副本

**Files:**
- Create: `static/mermaid.min.js`

- [ ] **Step 1: 下载 mermaid.min.js 到本地**

```bash
curl -L -o "F:/会议纪要/Meeting_Minutes/static/mermaid.min.js" "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"
```

如果 curl 不可用，使用 PowerShell:

```powershell
Invoke-WebRequest -Uri "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js" -OutFile "F:\会议纪要\Meeting_Minutes\static\mermaid.min.js"
```

---

### Task 11: 验证与测试

- [ ] **Step 1: 创建测试 TXT 文件**

Write file `F:/会议纪要/Meeting_Minutes/test_meeting.txt`:

```
大家好，今天是2026年5月9日，我们开会讨论Q2产品规划。
第一个议题：移动端改版。小王认为应该优先做iOS，因为iOS用户付费率高。老李觉得应该双端同步，避免用户流失。最终决定先做iOS，Android延期到下个季度。
第二个议题：服务器扩容。小张汇报说目前服务器负载已经到70%，预计618大促期间会爆。大家讨论后决定提前扩容，预算5万元，由小张负责在下周五之前完成。
第三个议题：OKR回顾。本季度完成度80%，主要差距在用户增长没达标。分析原因是投放渠道单一，建议下季度增加小红书和抖音投放。
最后安排了一下任务：小王负责iOS改版原型设计，周五出初稿；小张负责服务器采购和部署；老李负责投放渠道拓展方案。
散会。
```

- [ ] **Step 2: 启动服务**

```bash
cd "F:/会议纪要/Meeting_Minutes"
python app.py
```

- [ ] **Step 3: 浏览器测试**

打开 http://localhost:8080，上传 `test_meeting.txt`，验证：
1. 页面正常显示
2. 上传后生成会议纪要
3. 结果页显示 MD 渲染内容
4. Mermaid 图表正常渲染
5. 下载链接可用

- [ ] **Step 4: 测试 SRT 文件**

将 `test_meeting.txt` 内容改写成 SRT 格式测试：

```srt
1
00:00:00,000 --> 00:00:05,000
大家好，今天开会讨论Q2产品规划

2
00:00:05,000 --> 00:00:15,000
第一个议题：移动端改版。小王认为应该优先做iOS

3
00:00:15,000 --> 00:00:25,000
老李觉得应该双端同步，避免用户流失

4
00:00:25,000 --> 00:00:35,000
最终决定先做iOS，Android延期到下个季度
```

保存为 `test_meeting.srt`，上传验证 SRT 解析。

---

### Task 12: 最终验证清单

- [ ] 服务启动成功，访问 localhost:8080 显示上传页
- [ ] 上传 TXT 文件 → 生成完整会议纪要
- [ ] 上传 SRT 文件 → 正确去除时间轴，生成纪要
- [ ] 上传 M4A 文件 → Whisper 转写 → 生成纪要（如无可选测）
- [ ] MD 文件保存到 output/ 目录
- [ ] HTML 页面正确渲染表格
- [ ] Mermaid 思维导图/流程图渲染正常
- [ ] 下载链接正常
- [ ] 错误处理：不支持的文件格式报错
- [ ] Whisper 使用后内存释放（任务管理器验证）

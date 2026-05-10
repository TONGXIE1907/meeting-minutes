import asyncio
import json
import logging
import os
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

from engine import generate_minutes, save_output
from text_extractor import extract_text
from whisper_worker import is_audio_file, transcribe_audio

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Meeting Minutes Generator")

BASE_DIR = Path(__file__).parent
MAX_UPLOAD_SIZE = 500 * 1024 * 1024  # 500MB
STATUS_DIR = BASE_DIR / "uploads"

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _write_status(task_id: str, stage: str, percent: int, message: str, **extra):
    """写入任务状态到 JSON 文件。"""
    STATUS_DIR.mkdir(parents=True, exist_ok=True)
    status_path = STATUS_DIR / f"{task_id}_status.json"
    status = {"stage": stage, "percent": percent, "message": message, **extra}
    status_path.write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")


def _format_size(bytes_val: int) -> str:
    if bytes_val < 1024:
        return f"{bytes_val} B"
    elif bytes_val < 1048576:
        return f"{bytes_val / 1024:.1f} KB"
    else:
        return f"{bytes_val / 1048576:.1f} MB"


# ── Routes ──────────────────────────────────────────────


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/upload")
async def upload(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    ext = Path(file.filename).suffix.lower()
    supported = {".txt", ".srt", ".m4a", ".mp3", ".wav", ".ogg"}
    if ext not in supported:
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "error": f"不支持的文件格式: {ext}"},
        )

    safe_filename = Path(file.filename).name
    STATUS_DIR.mkdir(parents=True, exist_ok=True)
    save_path = STATUS_DIR / safe_filename

    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE:
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "error": f"文件过大（最大 500MB）"},
        )
    save_path.write_bytes(content)

    task_id = str(uuid.uuid4())
    _write_status(task_id, "uploading", 0, "文件已上传，开始处理...")

    background_tasks.add_task(
        process_file_background,
        task_id,
        str(save_path),
        safe_filename,
    )

    return {"task_id": task_id}


async def process_file_background(task_id: str, save_path: str, filename: str):
    try:
        loop = asyncio.get_event_loop()

        # 文本提取或音频转写
        if is_audio_file(save_path):
            _write_status(task_id, "transcribing", 15, "正在转写音频（可能需要 1-5 分钟）...")
            text = await loop.run_in_executor(None, transcribe_audio, save_path)
        else:
            _write_status(task_id, "extracting", 10, "正在提取文本...")
            text = await loop.run_in_executor(None, extract_text, save_path)

        if not text.strip():
            _write_status(task_id, "error", 0, "未能提取到文本内容，请检查文件是否为空")
            return

        # 生成纪要
        _write_status(task_id, "generating", 50, "正在调用 Claude Code 生成会议纪要...")
        markdown_output = await loop.run_in_executor(None, generate_minutes, text)

        # 保存结果
        _write_status(task_id, "saving", 90, "正在保存...")
        output_paths = save_output(markdown_output, str(BASE_DIR / "output"))

        _write_status(
            task_id,
            "done",
            100,
            "完成",
            result_file=output_paths["filename"],
            timestamp=output_paths["timestamp"],
        )

    except Exception as e:
        logger.exception(f"处理文件失败: {filename}")
        _write_status(task_id, "error", 0, str(e))

    finally:
        if os.path.exists(save_path):
            try:
                os.unlink(save_path)
            except OSError:
                pass


@app.get("/progress/{task_id}")
async def get_progress(task_id: str):
    status_path = STATUS_DIR / f"{task_id}_status.json"
    if not status_path.exists():
        return {"stage": "error", "percent": 0, "message": "任务不存在或已过期"}
    try:
        return json.loads(status_path.read_text(encoding="utf-8"))
    except Exception:
        return {"stage": "error", "percent": 0, "message": "无法读取任务状态"}


@app.get("/result/{task_id}", response_class=HTMLResponse)
async def get_result(request: Request, task_id: str):
    status_path = STATUS_DIR / f"{task_id}_status.json"
    if not status_path.exists():
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "error": "任务不存在或已过期"},
        )

    status = json.loads(status_path.read_text(encoding="utf-8"))
    if status.get("stage") != "done":
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "error": "任务尚未完成，请稍后再试"},
        )

    filename = status.get("result_file", "")
    md_path = BASE_DIR / "output" / filename
    if not md_path.exists():
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "error": "结果文件不存在"},
        )

    md_content = md_path.read_text(encoding="utf-8")

    # 清理状态文件
    try:
        os.unlink(status_path)
    except OSError:
        pass

    return templates.TemplateResponse(
        "result.html",
        {
            "request": request,
            "md_content": md_content,
            "md_filename": filename,
            "timestamp": status.get("timestamp", ""),
        },
    )


@app.get("/history", response_class=HTMLResponse)
async def history(request: Request):
    output_dir = BASE_DIR / "output"
    files = []
    for f in sorted(
        output_dir.glob("*.md"),
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    ):
        stat = f.stat()
        try:
            content = f.read_text(encoding="utf-8")
            preview = content[:100].replace("\n", " ").replace("\r", " ")
        except Exception:
            preview = ""
        files.append({
            "filename": f.name,
            "timestamp": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "size": stat.st_size,
            "size_str": _format_size(stat.st_size),
            "preview": preview,
        })

    return templates.TemplateResponse(
        "history.html",
        {"request": request, "files": files},
    )


@app.get("/view/{filename}", response_class=HTMLResponse)
async def view_minutes(request: Request, filename: str):
    safe_name = Path(filename).name
    output_dir = (BASE_DIR / "output").resolve()
    file_path = (output_dir / safe_name).resolve()

    if not str(file_path).startswith(str(output_dir)):
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "error": "无效的文件名"},
        )

    if not file_path.exists():
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "error": "文件不存在"},
        )

    md_content = file_path.read_text(encoding="utf-8")
    return templates.TemplateResponse(
        "result.html",
        {
            "request": request,
            "md_content": md_content,
            "md_filename": safe_name,
            "timestamp": "",
        },
    )


@app.get("/download/{filename}")
async def download(filename: str):
    safe_name = Path(filename).name
    output_dir = (BASE_DIR / "output").resolve()
    file_path = (output_dir / safe_name).resolve()

    if not str(file_path).startswith(str(output_dir)):
        return {"error": "无效的文件名"}

    if not file_path.exists():
        return {"error": "文件不存在"}

    return FileResponse(
        path=str(file_path),
        filename=safe_name,
        media_type="application/octet-stream",
    )


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8080)

import subprocess
import tempfile
import os
from pathlib import Path
from datetime import datetime

from prompt_template import build_prompt


def generate_minutes(transcript: str, timeout: int = 300) -> str:
    """调用 Claude Code CLI 生成会议纪要，返回 Markdown 文本。"""
    full_prompt = build_prompt(transcript)

    tmp_path = None
    result = None
    try:
        # 将 prompt 写入临时文件（避免命令行参数长度限制）
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".txt",
            encoding="utf-8",
            delete=False,
        ) as tmp:
            tmp_path = tmp.name
            tmp.write(full_prompt)

        with open(tmp_path, "r", encoding="utf-8") as stdin_file:
            result = subprocess.run(
                ["claude", "-p"],
                stdin=stdin_file,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
            )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Claude Code 调用超时（{timeout}s），请增加 timeout 参数或检查网络")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

    if result is None:
        raise RuntimeError("Claude Code 调用未能执行，请检查 claude CLI 是否可用")

    if result.returncode != 0:
        error_msg = result.stderr.strip() if result.stderr else "未知错误"
        raise RuntimeError(f"Claude Code 调用失败 (exit {result.returncode}): {error_msg}")

    output = result.stdout.strip()
    if not output:
        raise RuntimeError("Claude Code 返回了空内容，请检查 Claude Code 配置")

    return output


def save_output(markdown_content: str, output_dir: str = "output") -> dict:
    """保存 MD 文件，返回文件路径字典。"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    md_path = output_path / f"meeting_minutes_{timestamp}.md"
    md_path.write_text(markdown_content, encoding="utf-8")

    return {
        "md": str(md_path),
        "timestamp": timestamp,
        "filename": md_path.name,
    }

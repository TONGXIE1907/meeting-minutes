import re
from pathlib import Path


def extract_text(file_path: str) -> str:
    """根据扩展名提取纯文本：TXT 直接读，SRT 去时间轴，音频文件留给 whisper_worker。"""
    ext = Path(file_path).suffix.lower()

    if ext == ".txt":
        return _read_txt(file_path)
    elif ext == ".srt":
        return _read_srt(file_path)
    elif ext in (".m4a", ".mp3", ".wav", ".ogg"):
        return ""
    else:
        raise ValueError(f"不支持的文件格式: {ext}")


def _read_file_with_fallback(path: str) -> str:
    """尝试 UTF-8 读取，失败则回退到 GBK。"""
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return f.read()
    except UnicodeDecodeError:
        with open(path, "r", encoding="gbk") as f:
            return f.read()


def _read_txt(path: str) -> str:
    try:
        return _read_file_with_fallback(path)
    except FileNotFoundError:
        raise FileNotFoundError(f"文件不存在: {path}")
    except PermissionError:
        raise PermissionError(f"无法读取文件（权限不足）: {path}")
    except Exception as e:
        raise RuntimeError(f"读取 TXT 文件失败: {e}")


def _read_srt(path: str) -> str:
    """去除 SRT 序号和时间轴，只保留字幕正文。"""
    try:
        content = _read_file_with_fallback(path)
    except FileNotFoundError:
        raise FileNotFoundError(f"文件不存在: {path}")
    except PermissionError:
        raise PermissionError(f"无法读取文件（权限不足）: {path}")
    except Exception as e:
        raise RuntimeError(f"读取 SRT 文件失败: {e}")

    lines = content.strip().split("\n")
    text_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.isdigit():
            continue
        if re.match(r"\d{2}:\d{2}:\d{2}[,.]\d{2,3}\s*-->\s*\d{2}:\d{2}:\d{2}[,.]\d{2,3}", line):
            continue
        # 移除 HTML/SSA 字幕格式标签
        line = re.sub(r"<[^>]*>", "", line)
        text_lines.append(line)

    return "\n".join(text_lines)

import gc
import os
from pathlib import Path

# 国内访问 Hugging Face Hub 需要镜像，否则模型下载超时
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
# 模型缓存放在项目目录下，不占用 C 盘空间
os.environ.setdefault("HF_HOME", str(Path(__file__).resolve().parent / ".cache" / "huggingface"))

from faster_whisper import WhisperModel

AUDIO_EXTENSIONS = {".m4a", ".mp3", ".wav", ".ogg"}

# WingGet 安装的 ffmpeg 路径（重启终端前 PATH 可能未生效）
_FFMPEG_DIRS = [
    r"C:\Users\TONGXIE\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin",
]


def _ensure_ffmpeg_in_path():
    """确保 ffmpeg 在 PATH 中，否则 whisper 无法解码音频。"""
    for d in _FFMPEG_DIRS:
        if os.path.isdir(d) and d not in os.environ.get("PATH", ""):
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
            return


def transcribe_audio(file_path: str) -> str:
    """用 faster-whisper small 模型转写音频（int8 量化，CPU 推理），完成后立即释放内存。"""
    _ensure_ffmpeg_in_path()

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"音频文件不存在: {file_path}")
    if path.suffix.lower() not in AUDIO_EXTENSIONS:
        raise ValueError(f"不支持的音频格式: {path.suffix}，支持: {AUDIO_EXTENSIONS}")

    model = None
    try:
        model = WhisperModel("small", device="cpu", compute_type="int8")
        segments, _info = model.transcribe(str(path), language="zh")
        text = " ".join([s.text for s in segments])
        return text.strip()
    except Exception as e:
        raise RuntimeError(f"音频转写失败: {e}")
    finally:
        if model is not None:
            del model
            gc.collect()


def is_audio_file(file_path: str) -> bool:
    """判断是否为音频文件。"""
    return Path(file_path).suffix.lower() in AUDIO_EXTENSIONS

# Meeting Minutes Generator

An AI-powered meeting minutes generation tool. Upload meeting transcripts (TXT/SRT) or audio recordings (M4A), and get comprehensive meeting minutes with mind maps, flowcharts, and action items — all generated locally.

## Features

- **Multi-format Support**: Upload TXT, SRT, M4A, MP3, or WAV files
- **Speech-to-Text**: Efficient Chinese audio transcription using faster-whisper (small model, int8 quantization) on CPU
- **AI-Powered Generation**: Leverages local Claude Code CLI to produce detailed, thorough Markdown meeting minutes
- **Visual Diagrams**: Auto-generates Mermaid mind maps and flowcharts
- **Real-time Progress**: AJAX upload with progress polling for live feedback
- **History Browser**: View, review, and download previously generated minutes
- **Fully Local**: BS architecture, single-user, no database or authentication required

## Architecture

```
FastAPI + Jinja2 Templates + Vanilla HTML/CSS/JS
       │
       ├── whisper_worker.py  → faster-whisper STT
       ├── engine.py          → Claude Code CLI generation
       ├── text_extractor.py  → TXT/SRT parsing
       └── prompt_template.py → Prompt engineering
```

## Prerequisites

- Python 3.10+
- [Claude Code CLI](https://docs.anthropic.com/en/docs/claude-code) (configured and available)
- FFmpeg (required by Whisper for audio decoding)
- Windows / macOS / Linux

## Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/meeting-minutes.git
cd meeting-minutes

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

```bash
# Start the server
python app.py

# For Windows users, use the PowerShell launcher
# powershell -ExecutionPolicy Bypass -File start.ps1
```

Open `http://127.0.0.1:8080` in your browser and upload a file to begin.

## Project Structure

```
Meeting_Minutes/
├── app.py               # FastAPI application entry point
├── engine.py            # Claude Code CLI integration
├── whisper_worker.py    # faster-whisper speech-to-text
├── text_extractor.py    # Text file parser
├── prompt_template.py   # AI prompt templates
├── requirements.txt     # Python dependencies
├── start.ps1            # Windows PowerShell launcher
├── start.bat            # Alternative batch launcher
├── static/
│   ├── style.css        # Stylesheet
│   └── mermaid.min.js   # Mermaid diagram renderer
├── templates/
│   ├── index.html       # Upload page
│   ├── result.html      # Minutes display page
│   └── history.html     # History browser page
└── output/              # Generated minutes (git-ignored)
```

## Notes

- On first use with M4A files, faster-whisper will automatically download the model (~500 MB). Ensure a stable internet connection.
- Models are cached under the project's `.cache/huggingface/` directory.
- Users in China: a Hugging Face mirror (hf-mirror.com) is pre-configured for faster model downloads.
- This tool requires a working local Claude Code CLI installation.

## License

MIT

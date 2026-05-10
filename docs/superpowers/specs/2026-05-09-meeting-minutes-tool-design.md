# Meeting Minutes Generator — 设计规格

**日期**: 2026-05-09
**状态**: 已确认

## 概述

飞书妙记会议录音 → 文本上传 → Claude Code 解析 → 完整结构化会议纪要（MD + HTML 双输出）。

## 架构

BS 架构，本地 Python FastAPI Web 服务，浏览器操作。单用户本地工具。

## 技术栈

| 层 | 技术 |
|---|------|
| 后端 | Python 3.11+ / FastAPI |
| 前端 | Jinja2 模板 + 原生 HTML/CSS/JS |
| AI 引擎 | 本地 Claude Code CLI（子进程调用） |
| 语音识别 | openai-whisper small 模型（按需加载，用完释放） |
| 可视化 | Mermaid.js（本地文件，离线可用） |
| 输出 | Markdown + HTML |

## 项目结构

```
Meeting_Minutes/
├── app.py                    # FastAPI 主入口，路由
├── engine.py                 # Claude Code CLI 调用
├── whisper_worker.py         # Whisper 语音识别
├── prompt_template.py        # Prompt 模板
├── templates/
│   ├── index.html            # 上传页
│   └── result.html           # 结果预览页
├── static/
│   ├── style.css
│   └── mermaid.min.js
├── output/                   # 生成的纪要
├── uploads/                  # 临时上传文件
└── requirements.txt
```

## 核心流程

1. 用户通过浏览器打开 localhost:8080
2. 上传 TXT / SRT / M4A 文件
3. 文本提取模块处理：
   - TXT: 直接读取
   - SRT: 去时间轴和序号，合并为纯文本
   - M4A: Whisper small 模型转写为文本，完成后立即释放内存
4. 拼接 Prompt 模板（含会议纪要结构要求 + Mermaid 图表指令）
5. `claude --print` 子进程调用 Claude Code，传入文本 + Prompt
6. 解析 Claude 输出，提取 Markdown
7. MD 保存到 output/ 目录
8. HTML 使用 Jinja2 渲染，嵌入 Mermaid.js，支持思维导图/流程图/表格实时渲染
9. 浏览器展示结果，提供下载链接（MD + HTML）

## Prompt 设计 — 会议纪要结构

```
你是一位专业的会议记录员。请根据以下会议录音转写文本，生成一份完整、详尽的会议纪要。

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
用 mermaid mindmap 语法展示会议整体结构

## 流程图
（如有决策过程，用 mermaid flowchart 展示）

## 待办事项
| 序号 | 任务 | 负责人 | 截止时间 | 优先级 |
|------|------|--------|----------|--------|

## 下次会议计划（如有）
```

## 关键设计决策

- **Whisper 用完即释放**: 识别完成后 `del model; gc.collect()` 并结束子进程，不常驻内存
- **Claude Code 超时**: 子进程调用设置 300s 超时，防止长文本卡死
- **单一用户**: 无认证、无会话管理、无数据库
- **离线优先**: Mermaid.js 本地化，不依赖 CDN
- **文件保留**: output/ 目录按时间戳命名，不自动清理

## 依赖

```
fastapi
uvicorn
jinja2
openai-whisper
python-multipart
aiofiles
```

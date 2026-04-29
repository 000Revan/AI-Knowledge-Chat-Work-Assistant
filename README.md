# AI Knowledge Chat Work Assistant

一个基于 Streamlit、LangChain Agent、Chroma 向量库和 SQLite 会话存储的 AI 知识库聊天/工作助手。

## 功能

- 聊天模式：用于日常对话和陪伴式交流。
- 工作模式：检索本地知识库并回答问题。
- 自主模式：根据用户输入自动判断进入聊天或工作模式。
- 知识库管理：支持上传 `pdf`、`txt`、`csv`、`docx`、`xlsx` 文件并写入向量库。
- 会话管理：使用 SQLite 保存会话和消息。

## 环境准备

建议使用 Python 3.11 或更新版本。

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

复制环境变量模板：

```bash
cp .env.example .env
```

然后在 `.env` 中填写：

- `DASHSCOPE_API_KEY`
- `TAVILY_API_KEY`

## 启动

```bash
streamlit run app.py
```

## 目录说明

- `app.py`：主聊天页面。
- `pages/knowledge_management.py`：知识库管理页面。
- `agent/`：Agent 编排和工具。
- `rag/`：向量库和 RAG 服务。
- `model/`：模型工厂。
- `utils/`：配置、日志、数据库、文件处理等工具。
- `prompts/`：模式、聊天、工作和 RAG 提示词。
- `config/config.yml`：项目配置。

## 运行态数据

以下内容属于本地运行态数据，不建议提交到版本管理：

- `.env`
- `logs/`
- `chroma_db/`
- `data/SQLite/`
- `data/md5.text`
- `.idea/`

# AI Knowledge Chat Work Assistant

一个基于 Streamlit、LangChain/LangGraph Agent、Chroma 向量库、SQLite 会话存储和通义千问 DashScope 模型能力构建的本地知识库聊天与工作助手。

项目面向“本地资料问答 + 日常 AI 对话 + 可扩展工具调用”的场景：你可以上传 PDF、TXT、CSV、Word、Excel 等文件建立个人知识库，也可以在聊天、工作、自主三种模式之间切换，让助手根据不同任务选择合适的回答路径。

> 当前项目不会把 `.env`、`data/knowledge/`、`chroma_db/`、`data/SQLite/`、日志和 IDE 配置提交到 Git，适合保留本地私有资料。

## 项目预览

### 使用入口

```mermaid
flowchart LR
    A["启动 Streamlit 应用"] --> B["AI 对话聊天"]
    A --> C["知识库管理"]
    B --> D["自主模式 auto"]
    B --> E["聊天模式 chat"]
    B --> F["工作模式 work"]
    C --> G["上传知识文件"]
    C --> H["写入 Chroma 向量库"]
    C --> I["查看 / 删除已入库文件"]
```

### 主界面能力

| 区域 | 说明 |
| --- | --- |
| 功能导航 | 在“AI 对话聊天”和“知识库管理”两个页面之间切换 |
| 模式选择 | 支持 `auto`、`chat`、`work` 三种运行模式 |
| 会话管理 | 新建、切换、删除会话，历史消息保存到 SQLite |
| 对话窗口 | 使用流式输出展示 AI 回答 |
| 知识库管理 | 上传文件、入库向量、查看已入库文件、按文件删除向量记录 |

## 核心功能

### 1. 三种对话模式

#### 自主模式 `auto`

自主模式会先调用 `mode_select` 工具判断用户问题类型，再进入聊天或工作路径。

- 适合不想手动判断任务类型的场景
- 普通闲聊会走 `chat`
- 需要知识库、工作资料、文档检索的问题会走 `work`
- 实际生效模式会记录到消息数据中，方便后续区分上下文

#### 聊天模式 `chat`

聊天模式只调用 `chat_only`，不会检索本地知识库。

- 适合日常问答、陪伴式交流、开放讨论
- 回答更轻量
- 不会读取本地文档内容

#### 工作模式 `work`

工作模式会调用 `rag_work` 检索本地知识库，再结合检索上下文生成回答。

- 适合基于个人资料、文档、工作笔记的问答
- 默认从 Chroma 中召回相关片段
- 必要时可调用 `web_search` 使用 Tavily 搜索公开网络信息作为补充

```mermaid
sequenceDiagram
    participant U as 用户
    participant UI as Streamlit
    participant A as ReactAgent
    participant R as RagService
    participant V as Chroma
    participant M as DashScope 模型

    U->>UI: 输入问题
    UI->>A: query + mode
    alt auto 模式
        A->>M: 调用 mode_select 判断模式
        M-->>A: chat 或 work
    end
    alt chat 模式
        A->>R: chat_only(query)
        R->>M: 使用聊天提示词生成回答
    else work 模式
        A->>R: rag_work(query)
        R->>V: 检索相关文档片段
        V-->>R: 返回 top-k 文档
        R->>M: question + context 生成回答
    end
    A-->>UI: 流式输出最终回答
    UI-->>U: 展示并保存消息
```

### 2. 本地知识库管理

知识库管理页支持多文件上传，点击确认后才会写入向量库，避免 Streamlit 组件刷新导致重复入库。

支持文件类型：

- `pdf`
- `txt`
- `csv`
- `docx`
- `xlsx`

入库流程：

```mermaid
flowchart TD
    A["上传文件"] --> B["保存到 data/knowledge"]
    B --> C["计算文件 MD5"]
    C --> D{"是否已处理过"}
    D -- 是 --> E["跳过重复文件"]
    D -- 否 --> F["按文件类型加载内容"]
    F --> G["递归文本切分"]
    G --> H["写入 Chroma 向量库"]
    H --> I["记录 MD5 到 data/md5.text"]
```

删除流程：

- 读取 `data/md5.text` 中的已入库记录
- 根据文件 MD5 查询 Chroma 中的向量记录
- 删除向量记录并校验是否仍有残留
- 删除本地文件
- 从 MD5 记录中移除对应条目

### 3. 会话持久化

项目使用 SQLite 保存会话和消息：

- 会话表：保存会话标题、模式、创建时间、更新时间
- 消息表：保存用户和助手消息
- `actual_mode`：记录自主模式下最终实际走的是 `chat` 还是 `work`
- 会话按更新时间倒序展示
- 删除会话时会删除对应消息记录

默认数据库位置：

```text
data/SQLite/conversations.db
```

### 4. 模型与向量能力

模型工厂位于 `model/factory.py`：

| 能力 | 默认配置 |
| --- | --- |
| 聊天模型 | `qwen3-max` |
| Embedding 模型 | `text-embedding-v4` |
| 模型供应商 | DashScope / 通义千问 |
| 向量库 | Chroma |
| 检索数量 | `k: 3` |

配置文件位于：

```text
config/config.yml
```

## 技术架构

```mermaid
flowchart TB
    subgraph UI["前端界面"]
        A["app.py<br/>AI 对话聊天"]
        B["pages/knowledge_management.py<br/>知识库管理"]
    end

    subgraph Agent["Agent 层"]
        C["ReactAgent"]
        D["mode_select"]
        E["chat_only"]
        F["rag_work"]
        G["web_search"]
    end

    subgraph RAG["RAG 层"]
        H["RagService"]
        I["VectorStoreService"]
        J["Chroma 向量库"]
    end

    subgraph Data["本地数据"]
        K["data/knowledge<br/>知识文件"]
        L["data/md5.text<br/>去重记录"]
        M["data/SQLite<br/>会话数据库"]
        N["logs<br/>运行日志"]
    end

    subgraph Model["模型服务"]
        O["ChatTongyi"]
        P["DashScopeEmbeddings"]
        Q["TavilySearch"]
    end

    A --> C
    B --> I
    C --> D
    C --> E
    C --> F
    C --> G
    E --> H
    F --> H
    H --> I
    I --> J
    I --> K
    I --> L
    A --> M
    C --> O
    I --> P
    G --> Q
```

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/000Revan/AI-Knowledge-Chat-Work-Assistant.git
cd AI-Knowledge-Chat-Work-Assistant
```

### 2. 创建虚拟环境

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Git Bash：

```bash
python -m venv .venv
source .venv/Scripts/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

复制环境变量模板：

```bash
cp .env.example .env
```

在 `.env` 中填写：

```env
DASHSCOPE_API_KEY=your_dashscope_api_key
TAVILY_API_KEY=your_tavily_api_key
```

说明：

- `DASHSCOPE_API_KEY`：用于通义千问聊天模型和 embedding 模型
- `TAVILY_API_KEY`：用于工作模式下的网络搜索补充

### 5. 启动应用

```bash
streamlit run app.py
```

启动后浏览器会打开 Streamlit 页面。默认入口是 AI 对话聊天页，侧边栏可切换到知识库管理页。

## 使用指南

### 上传知识库文件

1. 打开侧边栏中的“知识库管理”
2. 选择一个或多个文件
3. 点击“确认上传到知识库”
4. 等待文件保存、切分、向量化和入库完成
5. 回到“AI 对话聊天”
6. 选择 `work` 或 `auto` 模式提问

### 基于知识库提问

推荐使用工作模式：

```text
请根据我的知识库，总结一下 AI Agent 的核心概念和常见面试题。
```

如果使用自主模式，系统会先判断这个问题是否需要进入工作模式。

### 日常聊天

推荐使用聊天模式：

```text
帮我把今天的学习计划安排得轻松一点。
```

聊天模式不会检索知识库，适合轻量对话。

## 配置说明

`config/config.yml` 负责控制知识库、模型、提示词等路径。

| 配置项 | 说明 | 示例 |
| --- | --- | --- |
| `collection_name` | Chroma collection 名称 | `agent` |
| `persist_directory` | Chroma 持久化目录 | `chroma_db` |
| `k` | 检索返回文档数量 | `3` |
| `data_path` | 知识库文件目录 | `data/knowledge` |
| `md5_hex_path` | 文件去重记录 | `data/md5.text` |
| `allow_knowledge_file_type` | 允许入库的文件类型 | `pdf/txt/csv/docx/xlsx` |
| `chunk_size` | 文本切分大小 | `200` |
| `chunk_overlap` | 切分重叠长度 | `20` |
| `chat_model_name` | 聊天模型 | `qwen3-max` |
| `embedding_model_name` | 向量模型 | `text-embedding-v4` |

## 目录结构

```text
.
├── app.py                         # Streamlit 主聊天页面
├── pages/
│   └── knowledge_management.py    # 知识库管理页面
├── agent/
│   ├── react_agent.py             # Agent 编排入口
│   └── tools/
│       ├── agent_tools.py         # mode_select / chat_only / rag_work / web_search
│       └── middleware.py          # Agent 中间件
├── rag/
│   ├── rag_service.py             # RAG 调用链
│   └── vector_store.py            # Chroma 向量库读写、入库、删除
├── model/
│   └── factory.py                 # 聊天模型和 Embedding 模型工厂
├── utils/
│   ├── config_handler.py          # 配置加载
│   ├── db_manager.py              # SQLite 会话与消息管理
│   ├── file_handler.py            # 文件加载、MD5、不同格式解析
│   ├── logger_handler.py          # 日志
│   ├── path_tool.py               # 路径处理
│   └── prompt_loader.py           # 提示词加载
├── prompts/                       # 系统、聊天、工作、模式判断等提示词
├── config/
│   └── config.yml                 # 项目配置
├── data/                          # 本地运行数据，不建议提交
├── chroma_db/                     # Chroma 持久化数据，不建议提交
├── logs/                          # 日志目录，不建议提交
├── requirements.txt               # Python 依赖
└── README.md
```

## 本地数据与隐私

以下内容默认不会提交到版本库：

```text
.env
logs/
chroma_db/
data/SQLite/
data/md5.text
data/external/
data/knowledge/
.idea/
```

其中：

- `.env` 保存 API Key
- `data/knowledge/` 保存你上传的原始知识文档
- `chroma_db/` 保存向量数据库
- `data/SQLite/` 保存本地会话记录
- `logs/` 保存运行日志

这意味着 GitHub 仓库只保存项目代码和模板配置，不保存你的私有知识文件和运行时数据。

## 常见问题

### 1. 为什么知识库问答没有引用我的文件？

可以依次检查：

- 文件是否已在“知识库管理”页点击确认上传
- 文件类型是否在允许范围内
- `data/md5.text` 是否记录了文件 MD5
- `chroma_db/` 是否生成向量库数据
- 当前聊天模式是否为 `work` 或 `auto`

### 2. 上传同一个文件会重复入库吗？

不会。项目会计算文件 MD5，并通过 `data/md5.text` 判断是否已经处理过。重复文件会被跳过。

### 3. 删除文件时会删除向量库中的内容吗？

会。知识库管理页删除文件时，会先根据 MD5 删除 Chroma 中对应的向量记录，并校验是否仍有残留，确认后再删除本地文件和 MD5 记录。

### 4. 为什么需要两个 API Key？

- DashScope Key 用于聊天模型和 embedding 模型
- Tavily Key 用于联网搜索补充信息

如果不使用联网搜索，核心的聊天和本地知识库问答仍主要依赖 DashScope。

### 5. 可以更换模型吗？

可以。修改 `config/config.yml`：

```yaml
chat_model_name: qwen3-max
embedding_model_name: text-embedding-v4
```

同时确保 `model/factory.py` 中的模型供应商支持对应模型名称。

## 开发说明

推荐开发流程：

```bash
pip install -r requirements.txt
streamlit run app.py
```

如果修改了知识库切分、embedding 或 Chroma collection 配置，建议清理本地测试数据后重新入库：

```text
chroma_db/
data/md5.text
```

注意：清理这些文件会影响本地知识库状态，请确认不需要保留当前入库结果后再操作。

## 项目定位

这个项目适合用作：

- 个人知识库问答助手
- 本地文档检索和总结工具
- LangChain Agent + RAG 学习项目
- Streamlit AI 应用原型
- 面向工作资料、学习资料、面试资料的轻量 AI 工作台

## License

当前仓库暂未声明开源许可证。若需要公开复用、分发或商业使用，建议先补充明确的 License 文件。

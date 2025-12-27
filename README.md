# LlamaIndex RAG 项目

基于 **LlamaIndex** 框架构建的 RAG（Retrieval Augmented Generation）系统，支持从 Notion 获取知识并构建知识库，提供智能问答功能。

## 功能特性

- 📚 **Notion集成**：从 Notion 页面或数据库自动加载知识
- 🗄️ **知识库构建**：使用 FAISS 向量数据库存储和检索知识
- 🤖 **智能问答**：基于检索增强生成（RAG）的问答系统
- 🚀 **API服务**：提供 FastAPI 接口，支持 HTTP 查询
- 💬 **命令行工具**：便捷的 CLI 命令进行知识库管理和查询

## 项目结构

```
llamaIndex/
├── src/
│   ├── main.py              # 命令行入口
│   ├── config/
│   │   └── settings.py      # 项目配置
│   ├── loaders/
│   │   └── notion_loader.py # Notion数据加载器
│   ├── knowledge_base/
│   │   └── builder.py       # 知识库构建器
│   ├── query/
│   │   └── engine.py        # RAG查询引擎
│   ├── api/
│   │   └── server.py        # FastAPI服务
│   └── utils/
│       └── logging.py       # 日志工具
├── data/                    # 数据目录（自动创建）
│   └── vectorstore/         # 向量存储目录
├── requirements.txt         # 依赖包
├── .env.example            # 环境变量示例
└── README.md               # 项目说明
```

## 快速开始

### 1. 安装依赖

```bash
cd llamaIndex
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填写配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，配置以下内容：

- **Notion配置**：
  - `NOTION_INTEGRATION_TOKEN`: Notion集成令牌（需要创建Notion Integration获取）
  - `NOTION_DATABASE_ID`: Notion数据库ID（可选，如果要从数据库加载）

- **模型配置**：
  - `EMBEDDING_MODEL`: Embedding模型名称
  - `EMBEDDING_MODEL_LOCAL_PATH`: 本地embedding模型路径
  - `LLM_MODEL`: Ollama模型名称
  - `OLLAMA_BASE_URL`: Ollama服务地址

### 3. 获取 Notion Integration Token

1. 访问 [Notion Integrations](https://www.notion.so/my-integrations)
2. 点击 "New integration"
3. 填写名称和描述，选择工作区
4. 复制 "Internal Integration Token"
5. 将需要访问的 Notion 页面或数据库分享给这个 Integration

### 4. 构建知识库

#### 从 Notion 数据库构建：

```bash
python src/main.py build --database-id <your_database_id>
```

#### 从指定页面构建：

```bash
python src/main.py build --page-ids "page_id_1,page_id_2,page_id_3"
```

#### 自定义参数：

```bash
python src/main.py build \
    --database-id <your_database_id> \
    --chunk-size 512 \
    --chunk-overlap 50
```

### 5. 使用命令行查询

```bash
python src/main.py ask "你的问题"
```

### 6. 启动 API 服务

```bash
python src/main.py serve
```

或者使用 uvicorn 直接启动：

```bash
uvicorn src.api.server:app --reload
```

API 服务启动后，可以访问：

- 根路径：http://localhost:8000/
- 健康检查：http://localhost:8000/health
- API文档：http://localhost:8000/docs

### 7. 使用 API 查询

```bash
# POST请求查询
curl -X POST "http://localhost:8000/query" \
     -H "Content-Type: application/json" \
     -d '{"question": "你的问题"}'

# GET请求检索（仅检索，不生成回答）
curl "http://localhost:8000/retrieve?question=你的问题&top_k=3"
```

## 配置说明

### Notion Integration 设置

1. 创建 Integration 后，需要将 Notion 页面或数据库分享给 Integration
2. 在页面右上角点击 "..." → "Add connections" → 选择你的 Integration
3. 获取页面ID：从页面URL中提取，格式为 `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`
4. 获取数据库ID：同样从数据库URL中提取

### 模型配置

- **Embedding模型**：默认使用 `BAAI/bge-small-zh-v1.5`，支持中英文
- **LLM模型**：使用 Ollama 本地模型，需要先启动 Ollama 服务
- 启动 Ollama：`ollama serve`
- 下载模型：`ollama pull llama2:7b-chat-q4_K_M`

## 使用示例

### 示例1：从数据库构建知识库

```bash
# 设置环境变量
export NOTION_INTEGRATION_TOKEN="secret_xxx"
export NOTION_DATABASE_ID="xxx-xxx-xxx"

# 构建知识库
python src/main.py build --database-id $NOTION_DATABASE_ID
```

### 示例2：查询知识库

```bash
python src/main.py ask "什么是机器学习？"
```

### 示例3：使用 Python API

```python
from src.knowledge_base.builder import KnowledgeBaseBuilder
from src.query.engine import RAGQueryEngine

# 加载索引
builder = KnowledgeBaseBuilder()
index = builder.load_index()

# 创建查询引擎
query_engine = RAGQueryEngine(index)

# 查询
answer = query_engine.query("你的问题")
print(answer)
```

## 常见问题

### 1. Notion Integration Token 无效

- 确保已创建 Integration 并复制了正确的 Token
- 确保已将页面/数据库分享给 Integration

### 2. 无法连接到 Ollama

- 确保 Ollama 服务正在运行：`ollama serve`
- 检查 `OLLAMA_BASE_URL` 配置是否正确
- 确保已下载对应的模型：`ollama pull <model_name>`

### 3. Embedding 模型加载失败

- 检查模型路径是否正确
- 确保模型文件完整（参考 langchain 项目中的模型目录）

### 4. 索引文件不存在

- 需要先运行 `build` 命令构建知识库
- 检查 `data/vectorstore/` 目录是否存在

## 技术栈

- **LlamaIndex**: RAG框架
- **FAISS**: 向量数据库
- **Ollama**: 本地LLM服务
- **FastAPI**: Web框架
- **HuggingFace**: Embedding模型

## 许可证

MIT License





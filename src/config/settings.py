"""项目配置"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]

# 加载根目录下的 .env 文件
load_dotenv(BASE_DIR / ".env")


class Settings:
    """项目统一配置对象"""
    
    # Notion相关配置
    notion_integration_token: str = os.getenv("NOTION_INTEGRATION_TOKEN", "")
    notion_database_id: str = os.getenv("NOTION_DATABASE_ID", "")
    
    # 模型配置
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")
    embedding_model_local_path: str = os.getenv(
        "EMBEDDING_MODEL_LOCAL_PATH", 
        str(BASE_DIR / "model" / "bge-small-zh-v1.5")
    )
    
    # LLM配置（Ollama）
    llm_model: str = os.getenv("LLM_MODEL", "llama2:7b-chat-q4_K_M")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    
    # 向量存储配置
    vectorstore_dir: Path = BASE_DIR / "data" / "vectorstore"
    
    # 检索配置
    top_k: int = int(os.getenv("TOP_K", "1"))
    similarity_top_k: int = int(os.getenv("SIMILARITY_TOP_K", "5"))
    
    # 数据目录
    data_dir: Path = BASE_DIR / "data"
    raw_data_dir: Path = data_dir / "raw"


settings = Settings()





"""Notion数据加载器"""
from typing import List, Optional
from llama_index.readers.notion import NotionPageReader
from llama_index.core import Document

from src.config.settings import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


def load_notion_pages(
    page_ids: Optional[List[str]] = None,
    database_id: Optional[str] = None
) -> List[Document]:
    """
    从Notion加载页面数据
    
    Args:
        page_ids: 要加载的页面ID列表，如果为None则从数据库加载
        database_id: Notion数据库ID，如果提供则加载数据库中的所有页面
    
    Returns:
        Document列表
    """
    if not settings.notion_integration_token:
        raise ValueError("NOTION_INTEGRATION_TOKEN 未设置，请在.env文件中配置")
    
    logger.info("开始从Notion加载数据...")
    
    try:
        reader = NotionPageReader(integration_token=settings.notion_integration_token)
        
        if database_id or settings.notion_database_id:
            # 从数据库加载
            db_id = database_id or settings.notion_database_id
            logger.info(f"从数据库加载: {db_id}")
            documents = reader.load_data(database_id=db_id)
        elif page_ids:
            # 从指定页面加载
            logger.info(f"从指定页面加载: {len(page_ids)} 个页面")
            documents = reader.load_data(page_ids=page_ids)
        else:
            raise ValueError("必须提供 page_ids 或 database_id")
        
        logger.info(f"成功加载 {len(documents)} 个文档")
        
        # 添加元数据
        for i, doc in enumerate(documents):
            if not doc.metadata:
                doc.metadata = {}
            doc.metadata["source"] = "notion"
            doc.metadata["doc_id"] = i
        
        return documents
    
    except Exception as e:
        logger.error(f"加载Notion数据失败: {str(e)}", exc_info=True)
        raise





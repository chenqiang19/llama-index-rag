"""FastAPI服务"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

from src.query.engine import RAGQueryEngine
from src.knowledge_base.builder import KnowledgeBaseBuilder
from src.utils.logging import get_logger

logger = get_logger(__name__)

app = FastAPI(title="LlamaIndex RAG API", version="1.0.0")

# 全局变量
query_engine: Optional[RAGQueryEngine] = None


class QueryRequest(BaseModel):
    """查询请求模型"""
    question: str
    top_k: Optional[int] = None


class QueryResponse(BaseModel):
    """查询响应模型"""
    answer: str
    question: str


@app.on_event("startup")
async def startup_event():
    """应用启动时加载索引"""
    global query_engine
    try:
        logger.info("启动时加载知识库索引...")
        builder = KnowledgeBaseBuilder()
        index = builder.load_index()
        
        # 验证索引是否有效
        try:
            # 尝试创建一个简单的检索器来验证索引
            from llama_index.core.retrievers import VectorIndexRetriever
            test_retriever = VectorIndexRetriever(
                index=index,
                similarity_top_k=1,
            )
            logger.info("索引验证成功")
        except Exception as e:
            logger.warning(f"索引验证时出现问题: {str(e)}")
        
        query_engine = RAGQueryEngine(index)
        logger.info("知识库索引和查询引擎加载完成")
    except FileNotFoundError:
        logger.warning("索引文件不存在，请先构建知识库")
    except Exception as e:
        logger.error(f"加载索引失败: {str(e)}", exc_info=True)


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "LlamaIndex RAG API",
        "status": "running",
        "query_engine_loaded": query_engine is not None
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "query_engine_loaded": query_engine is not None
    }


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    执行RAG查询
    
    Args:
        request: 查询请求
    
    Returns:
        查询响应
    """
    if query_engine is None:
        raise HTTPException(
            status_code=503,
            detail="查询引擎未加载，请先构建知识库"
        )
    
    try:
        logger.info(f"收到查询请求: {request.question}")
        answer = query_engine.query(request.question, top_k=request.top_k)
        logger.info(f"查询成功，回答长度: {len(answer) if answer else 0}")
        if not answer or len(answer.strip()) == 0:
            logger.warning("查询返回空答案")
        return QueryResponse(answer=answer, question=request.question)
    except Exception as e:
        logger.error(f"查询失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@app.get("/retrieve")
async def retrieve(question: str, top_k: Optional[int] = None):
    """
    仅执行检索，不生成回答
    
    Args:
        question: 用户问题
        top_k: 返回的文档数量
    
    Returns:
        检索到的文档列表
    """
    if query_engine is None:
        raise HTTPException(
            status_code=503,
            detail="查询引擎未加载，请先构建知识库"
        )
    
    try:
        nodes = query_engine.retrieve(question, top_k=top_k)
        logger.info(f"检索返回 {len(nodes)} 个节点")
        
        result = {
            "question": question,
            "nodes": [
                {
                    "text": node.text,
                    "score": getattr(node, 'score', None),
                    "metadata": getattr(node, 'metadata', {})
                }
                for node in nodes
            ]
        }
        logger.debug(f"检索结果: {len(result['nodes'])} 个节点")
        return result
    except Exception as e:
        logger.error(f"检索失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"检索失败: {str(e)}")





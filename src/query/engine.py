"""RAG查询引擎"""
from typing import Optional
from llama_index.core import VectorStoreIndex, QueryBundle
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.retrievers import VectorIndexRetriever
from llama_index.core.response_synthesizers import ResponseMode
from llama_index.llms.ollama import Ollama
from llama_index.core.prompts import PromptTemplate

from src.config.settings import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

# 自定义提示模板
CUSTOM_PROMPT = PromptTemplate(
    """你是一个专业的知识助手，基于以下检索到的上下文信息回答用户的问题。
如果上下文中没有相关信息，请明确说明，不要编造答案，如果检索中有问题相关的内容，请总结说明。

上下文信息：
{context_str}

用户问题：{query_str}

请用流畅、准确的中文回答：
"""
)


class RAGQueryEngine:
    """RAG查询引擎"""
    
    def __init__(self, index: VectorStoreIndex):
        """
        初始化查询引擎
        
        Args:
            index: VectorStoreIndex实例
        """
        self.index = index
        self.query_engine: Optional[RetrieverQueryEngine] = None
        self._build_query_engine()
    
    def _build_query_engine(self):
        """构建查询引擎"""
        logger.info("构建RAG查询引擎...")
        
        # 初始化LLM
        llm = Ollama(
            model=settings.llm_model,
            base_url=settings.ollama_base_url,
            temperature=0.1,
            request_timeout=120.0,
        )
        
        # 创建检索器
        retriever = VectorIndexRetriever(
            index=self.index,
            similarity_top_k=settings.similarity_top_k,
        )
        
        # 创建查询引擎
        self.query_engine = RetrieverQueryEngine.from_args(
            retriever=retriever,
            llm=llm,
            response_mode=ResponseMode.COMPACT,
            text_qa_template=CUSTOM_PROMPT,
        )
        
        logger.info("查询引擎构建完成")
    
    def query(self, question: str, top_k: Optional[int] = None) -> str:
        """
        执行查询
        
        Args:
            question: 用户问题
        
        Returns:
            回答内容
        """
        if self.query_engine is None:
            raise RuntimeError("查询引擎未初始化")
        
        logger.info(f"查询问题: {question}")
        
        try:
            # 先检查检索是否能找到相关内容
            retriever = self.query_engine.retriever
            query_bundle = QueryBundle(question)
            retrieved_nodes = retriever.retrieve(query_bundle)
            logger.info(f"检索到 {len(retrieved_nodes)} 个相关节点")
            if top_k:
                retrieved_nodes = retrieved_nodes[:top_k]
                logger.info(f"限制后返回 {len(retrieved_nodes)} 个节点")
            
            if len(retrieved_nodes) == 0:
                logger.warning("检索未找到任何相关内容")
                return "抱歉，在知识库中未找到与您的问题相关的信息。"
            
            # 执行完整查询
            response = self.query_engine.query(question)
            
            # 正确提取响应文本
            # LlamaIndex的Response对象通常有response属性
            if hasattr(response, 'response'):
                answer = str(response.response)
            elif hasattr(response, 'get_response'):
                answer = str(response.get_response())
            elif hasattr(response, 'response_txt'):
                answer = str(response.response_txt)
            else:
                # 最后尝试直接转换为字符串
                answer = str(response)
            
            # 清理答案（移除可能的额外空白）
            answer = answer.strip()
            
            logger.info(f"查询完成，回答长度: {len(answer)}")
            if answer:
                logger.debug(f"回答内容预览: {answer[:200]}...")  # 只记录前200个字符
            else:
                logger.warning("查询返回空答案")
            
            return answer if answer else "抱歉，无法生成回答。"
        except Exception as e:
            logger.error(f"查询失败: {str(e)}", exc_info=True)
            raise
    
    def retrieve(self, question: str, top_k: Optional[int] = None):
        """
        仅执行检索，不生成回答
        
        Args:
            question: 用户问题
            top_k: 返回的文档数量
        
        Returns:
            检索到的文档列表
        """
        if self.query_engine is None:
            raise RuntimeError("查询引擎未初始化")
        
        logger.info(f"检索问题: {question}, top_k: {top_k}")
        
        retriever = self.query_engine.retriever
        query_bundle = QueryBundle(question)
        
        nodes = retriever.retrieve(query_bundle)
        logger.info(f"检索到 {len(nodes)} 个节点")
        
        if top_k:
            nodes = nodes[:top_k]
            logger.info(f"限制后返回 {len(nodes)} 个节点")
        
        # 调试：记录节点信息
        for i, node in enumerate(nodes):
            logger.debug(f"节点 {i}: 文本长度={len(node.text)}, score={getattr(node, 'score', 'N/A')}")
        
        return nodes





"""知识库构建器"""
from pathlib import Path
from typing import Optional, List
from llama_index.core import VectorStoreIndex, StorageContext, load_index_from_storage
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.faiss import FaissVectorStore
import faiss

from src.config.settings import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


class KnowledgeBaseBuilder:
    """知识库构建器"""
    
    def __init__(self):
        self.embed_model: Optional[HuggingFaceEmbedding] = None
        self.index: Optional[VectorStoreIndex] = None
        
    def _get_embed_model(self) -> HuggingFaceEmbedding:
        """获取embedding模型"""
        if self.embed_model is None:
            logger.info(f"加载embedding模型: {settings.embedding_model_local_path}")
            self.embed_model = HuggingFaceEmbedding(
                model_name=settings.embedding_model_local_path,
                normalize=True,
            )
        return self.embed_model
    
    def get_embedding_dimension(self) -> int:
        """获取embedding维度"""
        embed_model = self._get_embed_model()
        if hasattr(embed_model, 'dim'):
            dimension = embed_model.dim
        # 方式2：兼容旧版LlamaIndex的get_dimension()方法
        elif hasattr(embed_model, 'get_dimension'):
            dimension = embed_model.get_dimension()
        # 方式3：兜底方案（手动推理维度，避免报错）
        else:
            # 用空字符串生成嵌入向量，获取维度（通用兼容）
            test_embedding = embed_model.get_text_embedding("")
            dimension = len(test_embedding)
        return dimension

    def build_from_documents(
        self,
        documents: List,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        persist_dir: Optional[Path] = None
    ) -> VectorStoreIndex:
        """
        从文档构建知识库
        
        Args:
            documents: 文档列表
            chunk_size: 文本块大小
            chunk_overlap: 文本块重叠大小
            persist_dir: 持久化目录，如果为None则使用默认目录
        
        Returns:
            VectorStoreIndex实例
        """
        logger.info(f"开始构建知识库，文档数量: {len(documents)}")
        
        # 文本分割器
        text_splitter = SentenceSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        
        # 获取embedding模型
        embed_model = self._get_embed_model()
        
        # 创建FAISS向量存储
        persist_dir = persist_dir or settings.vectorstore_dir
        persist_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建FAISS索引
        dimension = self.get_embedding_dimension()
        faiss_index = faiss.IndexFlatL2(dimension)
        
        vector_store = FaissVectorStore(faiss_index=faiss_index)
        
        # 创建存储上下文
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        
        # 构建索引
        logger.info("正在构建向量索引...")
        self.index = VectorStoreIndex.from_documents(
            documents,
            storage_context=storage_context,
            embed_model=embed_model,
            transformations=[text_splitter],
            show_progress=True,
        )
        # 持久化
        logger.info(f"正在保存索引到: {persist_dir}")
        self.index.storage_context.persist(persist_dir=str(persist_dir))
        
        # 手动保存 FAISS 索引文件（因为 FaissVectorStore 的 persist 可能不会自动保存）
        try:
            vs = self.index.storage_context.vector_store
            if isinstance(vs, FaissVectorStore):
                # 尝试不同的属性名来获取 faiss_index
                faiss_index_obj = None
                if hasattr(vs, 'faiss_index'):
                    faiss_index_obj = vs.faiss_index
                elif hasattr(vs, '_faiss_index'):
                    faiss_index_obj = vs._faiss_index
                elif hasattr(vs, 'index'):
                    faiss_index_obj = vs.index
                
                if faiss_index_obj is not None:
                    faiss_path = persist_dir / "faiss.index"
                    faiss.write_index(faiss_index_obj, str(faiss_path))
                    logger.info(f"已手动保存 FAISS 索引文件: {faiss_path}")
                else:
                    logger.warning("无法找到 FaissVectorStore 的索引对象")
        except Exception as e:
            logger.warning(f"保存 FAISS 索引文件时出错: {str(e)}", exc_info=True)

        # 额外调试信息：检查 faiss 文件与 embeddings_dict
        faiss_path = persist_dir / "faiss.index"
        if faiss_path.exists():
            logger.info("已保存 FAISS 索引文件: %s", str(faiss_path))
        else:
            logger.warning("未找到 FAISS 索引文件: %s", str(faiss_path))

        try:
            vs = self.index.storage_context.vector_store
            emb_dict = getattr(vs, 'embeddings_dict', None)
            if emb_dict is not None:
                logger.debug("向量存储 embeddings_dict 大小: %d", len(emb_dict))
            else:
                logger.debug("向量存储未找到 embeddings_dict 属性")
        except Exception:
            logger.debug("检查向量存储 embeddings 信息时发生异常", exc_info=True)

        logger.info("知识库构建完成")
        return self.index
    
    def load_index(self, persist_dir: Optional[Path] = None) -> VectorStoreIndex:
        """
        从磁盘加载索引
        
        Args:
            persist_dir: 持久化目录
        
        Returns:
            VectorStoreIndex实例
        """
        persist_dir = persist_dir or settings.vectorstore_dir
        
        if not persist_dir.exists():
            raise FileNotFoundError(f"索引目录不存在: {persist_dir}")
        
        logger.info(f"从 {persist_dir} 加载索引...")
        
        # 获取embedding模型
        embed_model = self._get_embed_model()
        
        # 尝试加载已保存的FAISS索引
        faiss_index_path = persist_dir / "faiss.index"
        if faiss_index_path.exists():
            logger.info("检测到FAISS索引文件，使用FaissVectorStore加载")
            try:
                # 加载已保存的FAISS索引
                dimension = self.get_embedding_dimension()
                faiss_index = faiss.read_index(str(faiss_index_path))
                logger.info(f"成功加载FAISS索引，维度: {dimension}, 向量数: {faiss_index.ntotal}")
                vector_store = FaissVectorStore(faiss_index=faiss_index)
                
                # 创建存储上下文
                storage_context = StorageContext.from_defaults(
                    vector_store=vector_store,
                    persist_dir=str(persist_dir)
                )
            except Exception as e:
                logger.error(f"加载FAISS索引失败: {str(e)}", exc_info=True)
                raise
        else:
            logger.warning("未找到FAISS索引文件，尝试使用默认向量存储加载")
            logger.warning("注意：如果构建时使用的是FaissVectorStore，但找不到faiss.index文件，")
            logger.warning("可能是持久化时出现问题。建议重新构建知识库。")
            
            # 检查是否有损坏的JSON文件
            json_files = list(persist_dir.glob("*.json"))
            if json_files:
                logger.warning(f"发现JSON文件: {[f.name for f in json_files]}")
                logger.warning("这些文件可能是之前使用SimpleVectorStore时创建的，")
                logger.warning("如果遇到编码错误，建议删除这些文件并重新构建。")
            
            # 使用默认的存储上下文加载（适用于SimpleVectorStore等）
            # 添加错误处理，如果JSON文件损坏，提供更清晰的错误信息
            try:
                storage_context = StorageContext.from_defaults(
                    persist_dir=str(persist_dir)
                )
            except UnicodeDecodeError as e:
                logger.error("加载向量存储时遇到编码错误，可能是文件损坏。")
                logger.error("建议删除 vectorstore 目录下的所有文件，然后重新构建知识库。")
                raise FileNotFoundError(
                    f"向量存储文件损坏或格式不匹配。"
                    f"请删除 {persist_dir} 目录并重新运行 build 命令。"
                ) from e
        
        # 加载索引
        logger.info("正在加载索引...")
        self.index = load_index_from_storage(
            storage_context=storage_context,
            embed_model=embed_model,
        )

        # 调试：检查加载后向量存储中是否有数据
        try:
            vs = self.index.storage_context.vector_store
            # 检查向量数量
            if hasattr(vs, 'client') and hasattr(vs.client, 'ntotal'):
                num_vectors = vs.client.ntotal
                logger.info(f"向量存储中的向量数量: {num_vectors}")
            elif hasattr(vs, 'data') and hasattr(vs.data, '__len__'):
                num_vectors = len(vs.data)
                logger.info(f"向量存储中的数据条目数: {num_vectors}")
            elif hasattr(vs, 'embeddings_dict'):
                num_vectors = len(vs.embeddings_dict)
                logger.info(f"向量存储中的embeddings数量: {num_vectors}")
            else:
                logger.warning("无法确定向量存储中的数据量")
            
            # 检查docstore
            docstore = self.index.storage_context.docstore
            if docstore and hasattr(docstore, 'docs'):
                num_docs = len(docstore.docs)
                logger.info(f"文档存储中的文档数量: {num_docs}")
        except Exception as e:
            logger.warning(f"检查向量存储信息时发生异常: {str(e)}", exc_info=True)

        logger.info("索引加载完成")
        return self.index


"""基本使用示例"""
from src.loaders.notion_loader import load_notion_pages
from src.knowledge_base.builder import KnowledgeBaseBuilder
from src.query.engine import RAGQueryEngine


def example_build_knowledge_base():
    """示例：构建知识库"""
    # 1. 从Notion加载数据
    print("从Notion加载数据...")
    documents = load_notion_pages(
        database_id="your_database_id_here"  # 替换为你的数据库ID
    )
    
    # 2. 构建知识库
    print("构建知识库...")
    builder = KnowledgeBaseBuilder()
    index = builder.build_from_documents(
        documents=documents,
        chunk_size=512,
        chunk_overlap=50,
    )
    print("知识库构建完成！")


def example_query():
    """示例：查询知识库"""
    # 1. 加载索引
    print("加载知识库索引...")
    builder = KnowledgeBaseBuilder()
    index = builder.load_index()
    
    # 2. 创建查询引擎
    query_engine = RAGQueryEngine(index)
    
    # 3. 执行查询
    question = "什么是机器学习？"
    print(f"问题: {question}")
    answer = query_engine.query(question)
    print(f"回答: {answer}")


if __name__ == "__main__":
    # 取消注释以运行示例
    # example_build_knowledge_base()
    # example_query()
    print("请取消注释上面的函数调用来运行示例")





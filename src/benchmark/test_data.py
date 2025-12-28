"""测试数据生成器"""
from typing import List
from pathlib import Path
import json

# 标准测试查询集（中文）
STANDARD_TEST_QUERIES = [
    "什么是机器学习？",
    "解释一下深度学习的基本概念",
    "自然语言处理的主要应用有哪些？",
    "什么是神经网络？",
    "如何训练一个语言模型？",
    "Transformer架构的核心思想是什么？",
    "什么是注意力机制？",
    "RAG系统的工作原理是什么？",
    "向量数据库的作用是什么？",
    "如何评估检索系统的性能？",
]

# 不同长度的测试查询
SHORT_QUERIES = [
    "什么是AI？",
    "深度学习",
    "NLP",
]

MEDIUM_QUERIES = [
    "请解释一下机器学习的基本原理和应用场景",
    "什么是Transformer模型，它有什么优势？",
    "RAG系统如何结合检索和生成？",
]

LONG_QUERIES = [
    "请详细解释一下Transformer架构中的自注意力机制是如何工作的，以及它在自然语言处理任务中的优势是什么？",
    "请说明RAG（检索增强生成）系统的完整工作流程，包括文档索引、查询检索和答案生成的各个步骤。",
    "请比较一下传统的机器学习方法和深度学习方法在自然语言处理任务中的优缺点，并举例说明。",
]


def load_test_queries_from_file(filepath: Path) -> List[str]:
    """从文件加载测试查询"""
    if not filepath.exists():
        return []
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            elif isinstance(data, dict) and "queries" in data:
                return data["queries"]
    except Exception:
        pass
    
    # 尝试按行读取
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            queries = [line.strip() for line in f if line.strip()]
            return queries
    except Exception:
        return []
    
    return []


def get_test_queries(
    query_type: str = "standard",
    custom_file: Path = None,
) -> List[str]:
    """
    获取测试查询
    
    Args:
        query_type: 查询类型 ("standard", "short", "medium", "long", "all")
        custom_file: 自定义查询文件路径
    
    Returns:
        测试查询列表
    """
    if custom_file:
        queries = load_test_queries_from_file(custom_file)
        if queries:
            return queries
    
    if query_type == "standard":
        return STANDARD_TEST_QUERIES
    elif query_type == "short":
        return SHORT_QUERIES
    elif query_type == "medium":
        return MEDIUM_QUERIES
    elif query_type == "long":
        return LONG_QUERIES
    elif query_type == "all":
        return STANDARD_TEST_QUERIES + SHORT_QUERIES + MEDIUM_QUERIES + LONG_QUERIES
    else:
        return STANDARD_TEST_QUERIES


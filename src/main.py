"""命令行入口"""
import typer
from typing import Optional, List
from pathlib import Path

from src.loaders.notion_loader import load_notion_pages
from src.knowledge_base.builder import KnowledgeBaseBuilder
from src.query.engine import RAGQueryEngine
from src.utils.logging import get_logger

logger = get_logger(__name__)
cli = typer.Typer(help="LlamaIndex RAG 项目命令行入口")


@cli.command()
def build(
    page_ids: Optional[str] = typer.Option(None, "--page-ids", help="Notion页面ID列表，用逗号分隔"),
    database_id: Optional[str] = typer.Option(None, "--database-id", help="Notion数据库ID"),
    chunk_size: int = typer.Option(512, "--chunk-size", help="文本块大小"),
    chunk_overlap: int = typer.Option(50, "--chunk-overlap", help="文本块重叠大小"),
):
    """
    从Notion构建知识库
    """
    try:
        # 解析页面ID
        notion_page_ids = None
        if page_ids:
            notion_page_ids = [pid.strip() for pid in page_ids.split(",")]
        
        # 加载Notion数据
        logger.info("开始从Notion加载数据...")
        documents = load_notion_pages(
            page_ids=notion_page_ids,
            database_id=database_id
        )
        
        if not documents:
            logger.error("未加载到任何文档")
            raise typer.Exit(code=1)
        
        # 构建知识库
        logger.info("开始构建知识库...")
        builder = KnowledgeBaseBuilder()
        index = builder.build_from_documents(
            documents=documents,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        
        logger.info("知识库构建完成！")
        
    except Exception as e:
        logger.error(f"构建知识库失败: {str(e)}", exc_info=True)
        raise typer.Exit(code=1)


@cli.command()
def ask(
    question: str = typer.Argument(..., help="要查询的问题"),
):
    """
    向知识库提问
    """
    try:
        # 加载索引
        logger.info("加载知识库索引...")
        builder = KnowledgeBaseBuilder()
        index = builder.load_index()
        
        # 创建查询引擎
        query_engine = RAGQueryEngine(index)
        
        # 执行查询
        answer = query_engine.query(question)
        
        typer.echo(f"\n问题: {question}")
        typer.echo(f"回答: {answer}\n")
        
    except FileNotFoundError as e:
        logger.error(f"索引文件不存在: {str(e)}")
        logger.info("请先运行 'python src/main.py build' 构建知识库")
        raise typer.Exit(code=1)
    except Exception as e:
        logger.error(f"查询失败: {str(e)}", exc_info=True)
        raise typer.Exit(code=1)


@cli.command()
def clean(
    confirm: bool = typer.Option(False, "--confirm", "-y", help="确认删除，无需交互"),
):
    """
    清理向量存储目录（删除所有索引文件）
    """
    from src.config.settings import settings
    
    vectorstore_dir = settings.vectorstore_dir
    
    if not vectorstore_dir.exists():
        logger.info(f"向量存储目录不存在: {vectorstore_dir}")
        return
    
    if not confirm:
        typer.echo(f"警告：此操作将删除 {vectorstore_dir} 目录下的所有文件！")
        if not typer.confirm("确定要继续吗？"):
            typer.echo("操作已取消")
            raise typer.Exit()
    
    try:
        import shutil
        shutil.rmtree(vectorstore_dir)
        vectorstore_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"已清理向量存储目录: {vectorstore_dir}")
        typer.echo("清理完成！请运行 'python src/main.py build' 重新构建知识库。")
    except Exception as e:
        logger.error(f"清理失败: {str(e)}", exc_info=True)
        raise typer.Exit(code=1)


@cli.command()
def benchmark(
    queries_file: Optional[Path] = typer.Option(None, "--queries-file", "-f", help="测试查询文件路径（JSON或文本）"),
    query_type: str = typer.Option("standard", "--query-type", "-t", help="查询类型: standard, short, medium, long, all"),
    iterations: int = typer.Option(10, "--iterations", "-i", help="查询迭代次数"),
    concurrent_workers: str = typer.Option("1,5,10", "--workers", "-w", help="并发工作线程数（逗号分隔）"),
    output_dir: Optional[Path] = typer.Option(None, "--output", "-o", help="结果输出目录"),
    skip_index_build: bool = typer.Option(False, "--skip-build", help="跳过索引构建测试"),
    skip_retrieval: bool = typer.Option(False, "--skip-retrieval", help="跳过检索测试"),
    skip_query: bool = typer.Option(False, "--skip-query", help="跳过查询测试"),
    skip_concurrent: bool = typer.Option(False, "--skip-concurrent", help="跳过并发测试"),
    no_monitor: bool = typer.Option(False, "--no-monitor", help="禁用系统资源监控"),
):
    """
    运行性能基准测试
    
    示例:
        python src/main.py benchmark
        python src/main.py benchmark --iterations 20 --workers "1,5,10,20"
        python src/main.py benchmark --queries-file queries.json --output results/
    """
    from src.benchmark import BenchmarkRunner, BenchmarkConfig
    from src.benchmark.test_data import get_test_queries
    
    try:
        # 获取测试查询
        test_queries = get_test_queries(
            query_type=query_type,
            custom_file=queries_file,
        )
        
        if not test_queries:
            logger.error("没有可用的测试查询")
            raise typer.Exit(code=1)
        
        logger.info(f"使用 {len(test_queries)} 个测试查询")
        
        # 解析并发工作线程数
        worker_list = [int(w.strip()) for w in concurrent_workers.split(",") if w.strip().isdigit()]
        if not worker_list:
            worker_list = [1, 5, 10]
        
        # 创建配置
        config = BenchmarkConfig(
            test_queries=test_queries,
            test_index_build=not skip_index_build,
            test_index_load=True,
            test_retrieval=not skip_retrieval,
            test_query=not skip_query,
            query_iterations=iterations,
            test_concurrent=not skip_concurrent,
            concurrent_workers=worker_list,
            monitor_system=not no_monitor,
            output_dir=output_dir or Path("benchmark_results"),
        )
        
        # 运行测试
        runner = BenchmarkRunner(config)
        result = runner.run()
        
        typer.echo(f"\n✅ 基准测试完成！")
        typer.echo(f"结果已保存到: {config.output_dir}")
        
    except Exception as e:
        logger.error(f"基准测试失败: {str(e)}", exc_info=True)
        raise typer.Exit(code=1)


@cli.command()
def serve(
    host: str = typer.Option("0.0.0.0", "--host", help="服务器主机"),
    port: int = typer.Option(8000, "--port", help="服务器端口"),
    reload: bool = typer.Option(False, "--reload", help="启用自动重载"),
):
    """
    启动API服务
    """
    import uvicorn
    uvicorn.run(
        "src.api.server:app",
        host=host,
        port=port,
        reload=reload,
    )


if __name__ == "__main__":
    cli()





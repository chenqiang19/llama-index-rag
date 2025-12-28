"""性能基准测试"""
import time
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import statistics

from src.knowledge_base.builder import KnowledgeBaseBuilder
from src.query.engine import RAGQueryEngine
from src.config.settings import settings
from src.utils.logging import get_logger
from .metrics import MetricsCollector, SystemMetrics

logger = get_logger(__name__)


@dataclass
class BenchmarkConfig:
    """基准测试配置"""
    # 测试查询
    test_queries: List[str] = field(default_factory=list)
    
    # 索引构建测试
    test_index_build: bool = True
    test_index_load: bool = True
    
    # 检索测试
    test_retrieval: bool = True
    retrieval_top_k_values: List[int] = field(default_factory=lambda: [1, 3, 5, 10])
    
    # 查询测试
    test_query: bool = True
    query_iterations: int = 10
    
    # 并发测试
    test_concurrent: bool = True
    concurrent_workers: List[int] = field(default_factory=lambda: [1, 5, 10])
    concurrent_queries_per_worker: int = 5
    
    # 系统监控
    monitor_system: bool = True
    monitor_interval: float = 0.5
    
    # 输出配置
    output_dir: Optional[Path] = None
    save_detailed_results: bool = True


def _make_json_serializable(obj: Any) -> Any:
    """将对象转换为JSON可序列化的格式"""
    if isinstance(obj, Path):
        return str(obj)
    elif isinstance(obj, dict):
        return {key: _make_json_serializable(value) for key, value in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_make_json_serializable(item) for item in obj]
    elif isinstance(obj, (int, float, str, bool, type(None))):
        return obj
    else:
        # 尝试转换为字符串
        try:
            return str(obj)
        except Exception:
            return repr(obj)


@dataclass
class BenchmarkResult:
    """基准测试结果"""
    config: BenchmarkConfig
    metrics: Dict[str, Any]
    timestamp: float = field(default_factory=time.time)
    duration_seconds: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典，确保所有值都是JSON可序列化的"""
        result = {
            "timestamp": self.timestamp,
            "duration_seconds": self.duration_seconds,
            "config": asdict(self.config),
            "metrics": self.metrics,
        }
        # 递归转换所有Path对象为字符串
        return _make_json_serializable(result)
    
    def save_json(self, filepath: Path):
        """保存为JSON文件"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
        logger.info(f"测试结果已保存到: {filepath}")


class BenchmarkRunner:
    """基准测试运行器"""
    
    def __init__(self, config: BenchmarkConfig):
        self.config = config
        self.metrics_collector = MetricsCollector()
        self.builder: Optional[KnowledgeBaseBuilder] = None
        self.index = None
        self.query_engine: Optional[RAGQueryEngine] = None
        self.start_time = time.time()
        self.result_filepath: Optional[Path] = None
        self._initialize_result_file()
        
    def _initialize_result_file(self):
        """初始化结果文件路径"""
        if self.config.output_dir:
            output_dir = Path(self.config.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            timestamp_str = time.strftime("%Y%m%d_%H%M%S", time.localtime(self.start_time))
            self.result_filepath = output_dir / f"benchmark_{timestamp_str}"
    
    def _save_intermediate_results(self, stage_name: str):
        """保存中间测试结果"""
        if not self.config.output_dir or not self.result_filepath:
            return
        
        try:
            duration = time.time() - self.start_time
            result = BenchmarkResult(
                config=self.config,
                metrics=self.metrics_collector.to_dict(),
                duration_seconds=duration,
            )
            
            # 保存JSON（每次覆盖更新）
            json_path = self.result_filepath.with_suffix('.json')
            result.save_json(json_path)
            logger.info(f"✅ [{stage_name}] 中间结果已保存: {json_path.name}")
            
            # 保存HTML（每次覆盖更新）
            html_path = self.result_filepath.with_suffix('.html')
            self._generate_html_report(result, html_path)
            logger.info(f"✅ [{stage_name}] HTML报告已更新: {html_path.name}")
            
        except Exception as e:
            logger.warning(f"保存中间结果时出错: {str(e)}", exc_info=True)
    
    def run(self) -> BenchmarkResult:
        """运行完整的基准测试"""
        logger.info("=" * 80)
        logger.info("开始性能基准测试")
        logger.info("=" * 80)
        
        # 启动系统监控
        if self.config.monitor_system:
            self.metrics_collector.start_monitoring(self.config.monitor_interval)
        
        try:
            # 1. 索引构建测试
            if self.config.test_index_build:
                logger.info("\n[1/5] 测试索引构建性能...")
                try:
                    self._test_index_build()
                    self._save_intermediate_results("索引构建测试")
                except Exception as e:
                    logger.error(f"索引构建测试失败: {str(e)}", exc_info=True)
                    self._save_intermediate_results("索引构建测试(失败)")
                    if not self.config.test_index_load:
                        raise
            
            # 2. 索引加载测试
            if self.config.test_index_load:
                logger.info("\n[2/5] 测试索引加载性能...")
                try:
                    self._test_index_load()
                    self._save_intermediate_results("索引加载测试")
                except Exception as e:
                    logger.error(f"索引加载测试失败: {str(e)}", exc_info=True)
                    self._save_intermediate_results("索引加载测试(失败)")
                    # 如果索引加载失败，后续测试无法进行
                    raise
            
            # 3. 检索性能测试
            if self.config.test_retrieval:
                logger.info("\n[3/5] 测试检索性能...")
                try:
                    self._test_retrieval()
                    self._save_intermediate_results("检索性能测试")
                except Exception as e:
                    logger.error(f"检索性能测试失败: {str(e)}", exc_info=True)
                    self._save_intermediate_results("检索性能测试(失败)")
            
            # 4. 查询性能测试
            if self.config.test_query:
                logger.info("\n[4/5] 测试查询性能...")
                try:
                    self._test_query()
                    self._save_intermediate_results("查询性能测试")
                except Exception as e:
                    logger.error(f"查询性能测试失败: {str(e)}", exc_info=True)
                    self._save_intermediate_results("查询性能测试(失败)")
            
            # 5. 并发性能测试
            if self.config.test_concurrent:
                logger.info("\n[5/5] 测试并发性能...")
                try:
                    self._test_concurrent()
                    self._save_intermediate_results("并发性能测试")
                except Exception as e:
                    logger.error(f"并发性能测试失败: {str(e)}", exc_info=True)
                    self._save_intermediate_results("并发性能测试(失败)")
            
        finally:
            # 停止系统监控
            if self.config.monitor_system:
                self.metrics_collector.stop_monitoring()
        
        duration = time.time() - self.start_time
        
        # 生成最终结果
        result = BenchmarkResult(
            config=self.config,
            metrics=self.metrics_collector.to_dict(),
            duration_seconds=duration,
        )
        
        # 保存最终结果
        if self.config.output_dir:
            self._save_results(result)
        
        # 打印摘要
        self._print_summary(result)
        
        logger.info("=" * 80)
        logger.info("性能基准测试完成")
        logger.info("=" * 80)
        
        return result
    
    def _test_index_build(self):
        """测试索引构建性能"""
        if not self.config.test_queries:
            logger.warning("没有测试查询，跳过索引构建测试")
            return
        
        # 这里需要实际的文档来构建索引
        # 为了测试，我们假设索引已经构建
        logger.info("索引构建测试需要实际的文档数据")
        logger.info("如果索引已存在，将测试加载性能")
    
    def _test_index_load(self):
        """测试索引加载性能"""
        start_time = time.time()
        try:
            self.builder = KnowledgeBaseBuilder()
            self.index = self.builder.load_index()
            duration = time.time() - start_time
            
            self.metrics_collector.record_operation(
                "index_load",
                duration,
                success=True,
                metadata={"vector_count": self._get_vector_count()},
            )
            logger.info(f"索引加载耗时: {duration:.3f}秒")
        except Exception as e:
            duration = time.time() - start_time
            self.metrics_collector.record_operation(
                "index_load",
                duration,
                success=False,
                error_message=str(e),
            )
            logger.error(f"索引加载失败: {str(e)}")
            raise
    
    def _test_retrieval(self):
        """测试检索性能"""
        if not self.query_engine:
            self._init_query_engine()
        
        if not self.config.test_queries:
            logger.warning("没有测试查询，跳过检索测试")
            return
        
        for top_k in self.config.retrieval_top_k_values:
            logger.info(f"测试检索性能 (top_k={top_k})...")
            
            for query in self.config.test_queries:
                start_time = time.time()
                try:
                    nodes = self.query_engine.retrieve(query, top_k=top_k)
                    duration = time.time() - start_time
                    
                    self.metrics_collector.record_operation(
                        "retrieval",
                        duration,
                        success=True,
                        metadata={
                            "top_k": top_k,
                            "query_length": len(query),
                            "nodes_retrieved": len(nodes),
                        },
                    )
                except Exception as e:
                    duration = time.time() - start_time
                    self.metrics_collector.record_operation(
                        "retrieval",
                        duration,
                        success=False,
                        error_message=str(e),
                        metadata={"top_k": top_k},
                    )
    
    def _test_query(self):
        """测试查询性能"""
        if not self.query_engine:
            self._init_query_engine()
        
        if not self.config.test_queries:
            logger.warning("没有测试查询，跳过查询测试")
            return
        
        # 预热
        logger.info("预热查询引擎...")
        try:
            self.query_engine.query(self.config.test_queries[0])
        except Exception:
            pass
        
        # 执行多次查询
        for iteration in range(self.config.query_iterations):
            for query in self.config.test_queries:
                start_time = time.time()
                try:
                    answer = self.query_engine.query(query)
                    duration = time.time() - start_time
                    
                    self.metrics_collector.record_operation(
                        "query",
                        duration,
                        success=True,
                        metadata={
                            "query_length": len(query),
                            "answer_length": len(answer) if answer else 0,
                            "iteration": iteration,
                        },
                    )
                except Exception as e:
                    duration = time.time() - start_time
                    self.metrics_collector.record_operation(
                        "query",
                        duration,
                        success=False,
                        error_message=str(e),
                        metadata={"iteration": iteration},
                    )
    
    def _test_concurrent(self):
        """测试并发性能"""
        if not self.query_engine:
            self._init_query_engine()
        
        if not self.config.test_queries:
            logger.warning("没有测试查询，跳过并发测试")
            return
        
        for num_workers in self.config.concurrent_workers:
            logger.info(f"测试并发性能 ({num_workers} 个并发工作线程)...")
            
            def run_query(query: str):
                start_time = time.time()
                try:
                    answer = self.query_engine.query(query)
                    duration = time.time() - start_time
                    return {
                        "success": True,
                        "duration": duration,
                        "query_length": len(query),
                        "answer_length": len(answer) if answer else 0,
                    }
                except Exception as e:
                    duration = time.time() - start_time
                    return {
                        "success": False,
                        "duration": duration,
                        "error": str(e),
                    }
            
            # 准备查询列表
            queries = self.config.test_queries * (
                (self.config.concurrent_queries_per_worker * num_workers) // len(self.config.test_queries) + 1
            )
            queries = queries[:self.config.concurrent_queries_per_worker * num_workers]
            
            # 并发执行
            start_time = time.time()
            with ThreadPoolExecutor(max_workers=num_workers) as executor:
                futures = [executor.submit(run_query, query) for query in queries]
                results = [future.result() for future in as_completed(futures)]
            
            total_duration = time.time() - start_time
            
            # 记录结果
            for result in results:
                self.metrics_collector.record_operation(
                    "concurrent_query",
                    result["duration"],
                    success=result["success"],
                    error_message=result.get("error"),
                    metadata={
                        "num_workers": num_workers,
                        "query_length": result.get("query_length", 0),
                        "answer_length": result.get("answer_length", 0),
                    },
                )
            
            success_count = sum(1 for r in results if r["success"])
            logger.info(
                f"并发测试完成: {num_workers} 工作线程, "
                f"{len(queries)} 查询, "
                f"{success_count}/{len(queries)} 成功, "
                f"总耗时: {total_duration:.3f}秒, "
                f"吞吐量: {len(queries)/total_duration:.2f} 查询/秒"
            )
    
    def _init_query_engine(self):
        """初始化查询引擎"""
        if not self.index:
            self._test_index_load()
        
        logger.info("初始化查询引擎...")
        self.query_engine = RAGQueryEngine(self.index)
    
    def _get_vector_count(self) -> int:
        """获取向量数量"""
        try:
            vs = self.index.storage_context.vector_store
            if hasattr(vs, 'client') and hasattr(vs.client, 'ntotal'):
                return vs.client.ntotal
            elif hasattr(vs, 'data') and hasattr(vs.data, '__len__'):
                return len(vs.data)
            elif hasattr(vs, 'embeddings_dict'):
                return len(vs.embeddings_dict)
        except Exception:
            pass
        return 0
    
    def _save_results(self, result: BenchmarkResult):
        """保存最终测试结果"""
        if not self.config.output_dir:
            return
        
        # 如果已经有中间结果文件，直接更新
        if self.result_filepath:
            json_path = self.result_filepath.with_suffix('.json')
            html_path = self.result_filepath.with_suffix('.html')
        else:
            # 否则创建新文件
            output_dir = Path(self.config.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            timestamp_str = time.strftime("%Y%m%d_%H%M%S", time.localtime(result.timestamp))
            json_path = output_dir / f"benchmark_{timestamp_str}.json"
            html_path = output_dir / f"benchmark_{timestamp_str}.html"
        
        # 保存JSON结果
        result.save_json(json_path)
        
        # 生成HTML报告
        self._generate_html_report(result, html_path)
    
    def _generate_html_report(self, result: BenchmarkResult, filepath: Path):
        """生成HTML报告"""
        html_content = self._create_html_report(result)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        logger.info(f"HTML报告已保存到: {filepath}")
    
    def _create_html_report(self, result: BenchmarkResult) -> str:
        """创建HTML报告内容"""
        metrics = result.metrics
        ops_stats = metrics.get("operations", {})
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>性能基准测试报告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 3px solid #4CAF50; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 30px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background-color: #4CAF50; color: white; }}
        tr:hover {{ background-color: #f5f5f5; }}
        .metric {{ display: inline-block; margin: 10px 20px 10px 0; padding: 15px; background: #e8f5e9; border-radius: 5px; }}
        .metric-label {{ font-weight: bold; color: #2e7d32; }}
        .metric-value {{ font-size: 24px; color: #1b5e20; }}
        .success {{ color: #4CAF50; }}
        .error {{ color: #f44336; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 性能基准测试报告</h1>
        <p><strong>测试时间:</strong> {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(result.timestamp))}</p>
        <p><strong>总耗时:</strong> {result.duration_seconds:.2f} 秒</p>
        
        <h2>📊 操作性能统计</h2>
"""
        
        for op_name, stats in ops_stats.items():
            if op_name == "_all":
                continue
            
            if stats:
                html += f"""
        <h3>{op_name.replace('_', ' ').title()}</h3>
        <table>
            <tr><th>指标</th><th>值</th></tr>
            <tr><td>总次数</td><td>{stats.get('count', 0)}</td></tr>
            <tr><td>成功率</td><td class="success">{stats.get('success_rate', 0)*100:.2f}%</td></tr>
            <tr><td>平均延迟 (ms)</td><td>{stats.get('mean_duration', 0)*1000:.2f}</td></tr>
            <tr><td>中位数延迟 (ms)</td><td>{stats.get('median_duration', 0)*1000:.2f}</td></tr>
            <tr><td>P95延迟 (ms)</td><td>{stats.get('p95_duration', 0)*1000:.2f}</td></tr>
            <tr><td>P99延迟 (ms)</td><td>{stats.get('p99_duration', 0)*1000:.2f}</td></tr>
            <tr><td>最小延迟 (ms)</td><td>{stats.get('min_duration', 0)*1000:.2f}</td></tr>
            <tr><td>最大延迟 (ms)</td><td>{stats.get('max_duration', 0)*1000:.2f}</td></tr>
            <tr><td>吞吐量 (ops/s)</td><td>{stats.get('throughput', 0):.2f}</td></tr>
        </table>
"""
        
        # 系统资源统计
        system_stats = metrics.get("system", {})
        if system_stats:
            html += """
        <h2>💻 系统资源使用</h2>
        <table>
            <tr><th>资源</th><th>平均值</th><th>最大值</th><th>最小值</th></tr>
"""
            if "cpu" in system_stats:
                html += f"""
            <tr>
                <td>CPU使用率 (%)</td>
                <td>{system_stats['cpu'].get('mean', 0):.2f}</td>
                <td>{system_stats['cpu'].get('max', 0):.2f}</td>
                <td>{system_stats['cpu'].get('min', 0):.2f}</td>
            </tr>
"""
            if "memory_mb" in system_stats:
                html += f"""
            <tr>
                <td>内存使用 (MB)</td>
                <td>{system_stats['memory_mb'].get('mean', 0):.2f}</td>
                <td>{system_stats['memory_mb'].get('max', 0):.2f}</td>
                <td>{system_stats['memory_mb'].get('min', 0):.2f}</td>
            </tr>
"""
            html += """
        </table>
"""
        
        html += """
    </div>
</body>
</html>
"""
        return html
    
    def _print_summary(self, result: BenchmarkResult):
        """打印测试摘要"""
        logger.info("\n" + "=" * 80)
        logger.info("测试摘要")
        logger.info("=" * 80)
        
        metrics = result.metrics
        ops_stats = metrics.get("operations", {})
        
        for op_name, stats in ops_stats.items():
            if op_name == "_all":
                continue
            
            if stats and stats.get("count", 0) > 0:
                logger.info(f"\n{op_name.replace('_', ' ').title()}:")
                logger.info(f"  总次数: {stats.get('count', 0)}")
                logger.info(f"  成功率: {stats.get('success_rate', 0)*100:.2f}%")
                logger.info(f"  平均延迟: {stats.get('mean_duration', 0)*1000:.2f} ms")
                logger.info(f"  P95延迟: {stats.get('p95_duration', 0)*1000:.2f} ms")
                logger.info(f"  吞吐量: {stats.get('throughput', 0):.2f} ops/s")
        
        system_stats = metrics.get("system", {})
        if system_stats:
            logger.info("\n系统资源:")
            if "cpu" in system_stats:
                logger.info(f"  CPU平均使用率: {system_stats['cpu'].get('mean', 0):.2f}%")
            if "memory_mb" in system_stats:
                logger.info(f"  内存平均使用: {system_stats['memory_mb'].get('mean', 0):.2f} MB")


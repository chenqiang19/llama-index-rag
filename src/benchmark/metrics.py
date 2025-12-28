"""性能指标收集器"""
import time
import psutil
import threading
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict
import statistics

from src.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class SystemMetrics:
    """系统资源指标"""
    cpu_percent: float
    memory_mb: float
    memory_percent: float
    timestamp: float = field(default_factory=time.time)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "cpu_percent": self.cpu_percent,
            "memory_mb": self.memory_mb,
            "memory_percent": self.memory_percent,
            "timestamp": self.timestamp,
        }


@dataclass
class OperationMetrics:
    """操作性能指标"""
    operation_name: str
    duration_seconds: float
    success: bool
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "operation_name": self.operation_name,
            "duration_seconds": self.duration_seconds,
            "success": self.success,
            "error_message": self.error_message,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
        }


class MetricsCollector:
    """性能指标收集器"""
    
    def __init__(self):
        self.operations: List[OperationMetrics] = []
        self.system_metrics: List[SystemMetrics] = []
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._monitor_interval = 0.5  # 每0.5秒收集一次系统指标
        
    def start_monitoring(self, interval: float = 0.5):
        """开始监控系统资源"""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._monitor_interval = interval
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
        logger.info("开始监控系统资源")
    
    def stop_monitoring(self):
        """停止监控系统资源"""
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=1.0)
        logger.info("停止监控系统资源")
    
    def _monitor_loop(self):
        """监控循环"""
        process = psutil.Process()
        while self._monitoring:
            try:
                cpu_percent = process.cpu_percent(interval=None)
                memory_info = process.memory_info()
                memory_mb = memory_info.rss / 1024 / 1024
                memory_percent = process.memory_percent()
                
                metrics = SystemMetrics(
                    cpu_percent=cpu_percent,
                    memory_mb=memory_mb,
                    memory_percent=memory_percent,
                )
                self.system_metrics.append(metrics)
            except Exception as e:
                logger.warning(f"收集系统指标时出错: {str(e)}")
            
            time.sleep(self._monitor_interval)
    
    def record_operation(
        self,
        operation_name: str,
        duration_seconds: float,
        success: bool = True,
        error_message: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """记录操作指标"""
        metrics = OperationMetrics(
            operation_name=operation_name,
            duration_seconds=duration_seconds,
            success=success,
            error_message=error_message,
            metadata=metadata or {},
        )
        self.operations.append(metrics)
    
    def get_operation_stats(self, operation_name: Optional[str] = None) -> Dict[str, Any]:
        """获取操作统计信息"""
        if operation_name:
            ops = [op for op in self.operations if op.operation_name == operation_name]
        else:
            ops = self.operations
        
        if not ops:
            return {}
        
        durations = [op.duration_seconds for op in ops]
        success_count = sum(1 for op in ops if op.success)
        total_count = len(ops)
        
        return {
            "count": total_count,
            "success_count": success_count,
            "success_rate": success_count / total_count if total_count > 0 else 0,
            "min_duration": min(durations),
            "max_duration": max(durations),
            "mean_duration": statistics.mean(durations),
            "median_duration": statistics.median(durations),
            "stdev_duration": statistics.stdev(durations) if len(durations) > 1 else 0,
            "p50_duration": statistics.median(durations),
            "p95_duration": self._percentile(durations, 0.95),
            "p99_duration": self._percentile(durations, 0.99),
            "total_duration": sum(durations),
            "throughput": total_count / sum(durations) if sum(durations) > 0 else 0,
        }
    
    def get_system_stats(self) -> Dict[str, Any]:
        """获取系统资源统计信息"""
        if not self.system_metrics:
            return {}
        
        cpu_values = [m.cpu_percent for m in self.system_metrics]
        memory_mb_values = [m.memory_mb for m in self.system_metrics]
        memory_percent_values = [m.memory_percent for m in self.system_metrics]
        
        return {
            "cpu": {
                "mean": statistics.mean(cpu_values),
                "max": max(cpu_values),
                "min": min(cpu_values),
            },
            "memory_mb": {
                "mean": statistics.mean(memory_mb_values),
                "max": max(memory_mb_values),
                "min": min(memory_mb_values),
            },
            "memory_percent": {
                "mean": statistics.mean(memory_percent_values),
                "max": max(memory_percent_values),
                "min": min(memory_percent_values),
            },
            "sample_count": len(self.system_metrics),
        }
    
    def _percentile(self, data: List[float], percentile: float) -> float:
        """计算百分位数"""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile)
        if index >= len(sorted_data):
            index = len(sorted_data) - 1
        return sorted_data[index]
    
    def clear(self):
        """清空所有指标"""
        self.operations.clear()
        self.system_metrics.clear()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        operation_stats = {}
        operation_names = set(op.operation_name for op in self.operations)
        
        for op_name in operation_names:
            operation_stats[op_name] = self.get_operation_stats(op_name)
        
        # 添加总体统计
        if self.operations:
            operation_stats["_all"] = self.get_operation_stats()
        
        return {
            "operations": operation_stats,
            "system": self.get_system_stats(),
            "total_operations": len(self.operations),
            "total_system_samples": len(self.system_metrics),
        }


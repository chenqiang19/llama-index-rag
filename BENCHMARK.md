# 性能基准测试指南

本项目的性能基准测试模块提供了符合行业标准的综合性能测试，包括索引构建、检索和LLM回答等各个环节的性能评估。

## 功能特性

### 📊 测试覆盖

- **索引构建性能**: 测试索引构建的时间和资源消耗
- **索引加载性能**: 测试索引从磁盘加载的延迟
- **检索性能**: 测试不同top_k值下的检索延迟和吞吐量
- **查询性能**: 测试完整RAG查询（检索+生成）的延迟和吞吐量
- **并发性能**: 测试多线程并发查询的性能表现
- **系统资源监控**: 实时监控CPU、内存使用情况

### 📈 性能指标

- **延迟指标**: 平均延迟、中位数延迟、P95延迟、P99延迟、最小/最大延迟
- **吞吐量**: 每秒操作数 (ops/s)
- **成功率**: 操作成功率和错误统计
- **资源使用**: CPU使用率、内存使用量

### 📄 报告格式

- **JSON报告**: 详细的机器可读格式
- **HTML报告**: 美观的可视化报告，包含图表和统计表格

## 快速开始

### 1. 安装依赖

确保已安装所有依赖：

```bash
pip install -r requirements.txt
```

### 2. 准备知识库

在运行基准测试之前，确保已经构建了知识库：

```bash
python src/main.py build --database-id <your_database_id>
```

### 3. 运行基准测试

#### 基本用法

```bash
# 使用默认配置运行完整测试
python src/main.py benchmark
```

#### 自定义配置

```bash
# 指定查询类型和迭代次数
python src/main.py benchmark --query-type all --iterations 20

# 指定并发工作线程数
python src/main.py benchmark --workers "1,5,10,20"

# 使用自定义查询文件
python src/main.py benchmark --queries-file queries.json

# 指定输出目录
python src/main.py benchmark --output results/

# 跳过某些测试
python src/main.py benchmark --skip-retrieval --skip-concurrent
```

## 命令行参数

| 参数 | 简写 | 说明 | 默认值 |
|------|------|------|--------|
| `--queries-file` | `-f` | 测试查询文件路径（JSON或文本） | None |
| `--query-type` | `-t` | 查询类型: standard, short, medium, long, all | standard |
| `--iterations` | `-i` | 查询迭代次数 | 10 |
| `--workers` | `-w` | 并发工作线程数（逗号分隔） | "1,5,10" |
| `--output` | `-o` | 结果输出目录 | benchmark_results |
| `--skip-build` | | 跳过索引构建测试 | False |
| `--skip-retrieval` | | 跳过检索测试 | False |
| `--skip-query` | | 跳过查询测试 | False |
| `--skip-concurrent` | | 跳过并发测试 | False |
| `--no-monitor` | | 禁用系统资源监控 | False |

## 测试查询类型

### 内置查询类型

- **standard**: 标准测试查询集（10个查询）
- **short**: 短查询（3个查询）
- **medium**: 中等长度查询（3个查询）
- **long**: 长查询（3个查询）
- **all**: 所有查询（19个查询）

### 自定义查询文件

支持两种格式：

#### JSON格式

```json
[
  "查询1",
  "查询2",
  "查询3"
]
```

或

```json
{
  "queries": [
    "查询1",
    "查询2",
    "查询3"
  ]
}
```

#### 文本格式

每行一个查询：

```
查询1
查询2
查询3
```

## 测试结果

### 输出文件

测试完成后，会在输出目录生成以下文件：

- `benchmark_YYYYMMDD_HHMMSS.json`: JSON格式的详细结果
- `benchmark_YYYYMMDD_HHMMSS.html`: HTML格式的可视化报告

### 结果解读

#### JSON报告结构

```json
{
  "timestamp": 1234567890.123,
  "duration_seconds": 120.5,
  "config": { ... },
  "metrics": {
    "operations": {
      "index_load": {
        "count": 1,
        "success_rate": 1.0,
        "mean_duration": 2.5,
        "p95_duration": 2.5,
        "throughput": 0.4
      },
      "retrieval": { ... },
      "query": { ... }
    },
    "system": {
      "cpu": {
        "mean": 45.2,
        "max": 89.5,
        "min": 12.3
      },
      "memory_mb": { ... }
    }
  }
}
```

#### 关键指标说明

- **mean_duration**: 平均延迟（秒）
- **p95_duration**: 95%的请求在此延迟内完成
- **p99_duration**: 99%的请求在此延迟内完成
- **throughput**: 吞吐量（操作/秒）
- **success_rate**: 成功率（0-1）

## 性能基准参考

### 典型性能指标（参考值）

| 操作 | 平均延迟 | P95延迟 | 吞吐量 |
|------|----------|---------|--------|
| 索引加载 | 1-5秒 | 2-6秒 | - |
| 检索 (top_k=5) | 50-200ms | 100-300ms | 5-20 ops/s |
| 完整查询 | 2-10秒 | 5-15秒 | 0.1-0.5 ops/s |

*注：实际性能取决于硬件配置、模型大小、数据量等因素*

## 最佳实践

### 1. 测试环境

- 使用与生产环境相似的硬件配置
- 确保系统资源充足（CPU、内存）
- 关闭不必要的后台程序

### 2. 测试策略

- **开发阶段**: 使用少量查询快速验证
- **性能调优**: 使用完整测试集进行详细分析
- **生产前**: 进行压力测试和并发测试

### 3. 结果分析

- 关注P95和P99延迟，而非仅看平均值
- 对比不同配置下的性能差异
- 监控系统资源使用，识别瓶颈
- 定期运行测试，跟踪性能变化

### 4. 性能优化

- **检索优化**: 调整top_k值，平衡准确性和速度
- **并发优化**: 根据系统资源调整并发数
- **模型优化**: 考虑使用更小的模型或量化
- **缓存策略**: 对常见查询实施缓存

## 示例场景

### 场景1: 快速性能检查

```bash
python src/main.py benchmark --iterations 5 --skip-concurrent
```

### 场景2: 完整性能评估

```bash
python src/main.py benchmark \
  --query-type all \
  --iterations 20 \
  --workers "1,5,10,20" \
  --output performance_report_$(date +%Y%m%d)
```

### 场景3: 检索性能专项测试

```bash
python src/main.py benchmark \
  --skip-query \
  --skip-concurrent \
  --iterations 50
```

### 场景4: 并发压力测试

```bash
python src/main.py benchmark \
  --skip-retrieval \
  --workers "1,5,10,20,50" \
  --iterations 10
```

## 故障排查

### 常见问题

1. **测试失败**: 检查知识库是否已构建
2. **内存不足**: 减少并发数或迭代次数
3. **LLM超时**: 检查Ollama服务是否正常运行
4. **结果为空**: 检查测试查询是否匹配知识库内容

### 调试技巧

- 使用 `--no-monitor` 减少资源消耗
- 使用少量查询进行快速测试
- 查看日志输出了解详细错误信息

## 扩展开发

### 添加自定义指标

在 `src/benchmark/metrics.py` 中扩展 `MetricsCollector` 类：

```python
def record_custom_metric(self, name: str, value: float):
    """记录自定义指标"""
    # 实现自定义指标收集逻辑
    pass
```

### 添加新的测试场景

在 `src/benchmark/benchmark.py` 中扩展 `BenchmarkRunner` 类：

```python
def _test_custom_scenario(self):
    """自定义测试场景"""
    # 实现自定义测试逻辑
    pass
```

## 参考资源

- [LlamaIndex文档](https://docs.llamaindex.ai/)
- [性能测试最佳实践](https://en.wikipedia.org/wiki/Benchmark_(computing))
- [系统性能监控](https://psutil.readthedocs.io/)

## 贡献

欢迎提交问题和改进建议！


"""日志工具"""
import logging
import sys
from pathlib import Path

def get_logger(name: str) -> logging.Logger:
    """获取logger实例"""
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        # 调试排查时使用 DEBUG 级别，部署时可改回 INFO
        logger.setLevel(logging.DEBUG)
        
        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)
        
        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        
        logger.addHandler(console_handler)
        logger.propagate = False
    
    return logger





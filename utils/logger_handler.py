# 日志工具
import logging
import os
from utils.path_tool import get_abs_path
from datetime import datetime

# 日志保存的根目录
LOG_ROOT = get_abs_path('logs')
# 确保日志目录存在（创建指定的日志目录，目录不存在就新建，已存在就忽略）
os.makedirs(LOG_ROOT, exist_ok=True)

# 基础日志格式配置
DEFAULT_LOG_FORMAT = logging.Formatter(
    # 时间-日志器名称-日志级别(error、info、debug)-文件名:文件哪一行-日志信息
    "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"
)


def get_logger(
        name: str = "agent",
        console_level: int = logging.INFO,
        file_level: int = logging.DEBUG,
        log_file: str = None,
) -> logging.Logger:
    """
    获取日志对象
    :param name:日志名称
    :param console_level:控制台日志级别
    :param file_level: 文件日志级别
    :param log_file: 日志文件路径
    :return: 日志对象
    """
    logger = logging.getLogger(name)  # 创建日志管理器
    logger.setLevel(logging.DEBUG)  # 设置日志级别（DEBUG）

    # 避免重复添加Handler
    if logger.handlers:
        return logger

    # 控制台Handler
    console_handler = logging.StreamHandler()  # 创建控制台Handler（流式）
    console_handler.setLevel(console_level)  # 设置日志级别
    console_handler.setFormatter(DEFAULT_LOG_FORMAT)  # 设置日志格式

    logger.addHandler(console_handler)  # 添加

    # 文件Handler
    if not log_file:  # 日志文件的存放路劲
        log_file = os.path.join(LOG_ROOT, f"{name}_{datetime.now().strftime('%Y-%m-%d')}.log")

    file_handler = logging.FileHandler(log_file, encoding="utf-8")  # 创建文件Handler
    file_handler.setLevel(file_level)  # 设置日志级别
    file_handler.setFormatter(DEFAULT_LOG_FORMAT)  # 设置日志格式
    logger.addHandler(file_handler)  # 添加
    return logger


# 快捷获取日志器
logger = get_logger()

if __name__ == '__main__':
    logger.info("信息日志")
    logger.error("错误日志")
    logger.warning("警告日志")
    logger.debug("调试日志")

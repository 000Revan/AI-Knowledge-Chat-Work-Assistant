# 文件处理工具类
import hashlib

from langchain_community.document_loaders import PyPDFLoader, TextLoader, CSVLoader, UnstructuredWordDocumentLoader, \
    UnstructuredExcelLoader
from langchain_core.documents import Document
import os
from utils.logger_handler import logger


# 获取文件的md5的十六进制字符串
def get_file_md5_hex(file_path: str):
    """
    获取文件的md5的十六进制字符串
    :param file_path: 文件路径
    :return: 文件的md5的十六进制字符串
    """
    # 判断文件是否存在
    if not os.path.exists(file_path):
        logger.error(f"[计算文件MD5]文件不存在：{file_path}")
        return
    # 判断是否是文件
    if not os.path.isfile(file_path):
        logger.error(f"[计算文件MD5]路径不是文件：{file_path}")

    md5_obj = hashlib.md5()

    # 4KB分片，避免文件过大导致内存溢出
    chunk_size = 4096
    try:
        with open(file_path, "rb") as f:
            while chunk := f.read(chunk_size):
                md5_obj.update(chunk)
            md5_hex = md5_obj.hexdigest()
            return md5_hex
    except Exception as e:
        logger.error(f"[计算文件MD5]计算文件{file_path}MD5失败,错误信息：{str(e)}")
        return None


# 返回文件及内的文件列表（允许的文件后缀）
def listdir_with_allowed_type(path: str, allowed_type: tuple[str]):
    """
    返回文件夹内的文件列表（允许的文件后缀）
    :param path: 文件路径
    :param allowed_type:允许的文件后缀
    :return: 文件列表
    """
    # 创建空列表
    files = []
    # 判断文件路径是否为文件夹
    if not os.path.isdir(path):
        logger.error(f"[获取允许的文件类型]{path}不是文件夹")
        return allowed_type

    for f in os.listdir(path):  # 遍历文件夹内的文件
        if f.endswith(allowed_type):  # 判断文件后缀
            files.append(os.path.join(path, f))  # 将文件路径与文件名组合并添加仅列表中

    return tuple(files)  # 转换为元组，不允许改变


# 加载PDF文件
def pdf_loader(file_path: str, password: str = None) -> list[Document]:
    return PyPDFLoader(file_path, password).load()


# 加载txt文档
def txt_loader(file_path: str) -> list[Document]:
    return TextLoader(file_path, encoding="utf-8").load()


# 加载CSV文件
def csv_loader(file_path: str) -> list[Document]:
    return CSVLoader(file_path,encoding="utf-8").load()


# 加载word文档
def docx_loader(file_path: str) -> list[Document]:
    return UnstructuredWordDocumentLoader(file_path, mode="elements").load()


# 加载Excel文件
def excel_loader(file_path: str) -> list[Document]:
    return UnstructuredExcelLoader(file_path, mode="elements").load()

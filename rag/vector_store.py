import os.path
from datetime import datetime

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from utils.config_handler import config
from utils.file_handler import pdf_loader, txt_loader, csv_loader, docx_loader, excel_loader, listdir_with_allowed_type, \
    get_file_md5_hex
from utils.path_tool import get_abs_path
from utils.logger_handler import logger
from model.factory import embeddings_model


class VectorStoreService:
    def __init__(self):
        self.vector_store = Chroma(
            collection_name=config["collection_name"],
            embedding_function=embeddings_model,
            persist_directory=get_abs_path(config["persist_directory"])
        )
        # 递归文本分割器
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=config["chunk_size"],
            chunk_overlap=config["chunk_overlap"],
            separators=config["separators"],
            length_function=len,
        )

    # 获取检索器对象
    def get_retriever(self):
        return self.vector_store.as_retriever(search_kwargs={"k": config["k"]})

    def load_documents(self):
        """
        从数据文件夹内读取数据文件，转为向量存入向量库
        要计算文件的MD5做去重
        :return: None
        """

        def check_md5_hex(md5_for_check: str):
            """
            判断文件md5是否已经处理过
            :param md5_for_check: 文件路径
            :return: True:已经处理过，False:没有处理过
            """
            if not os.path.exists(get_abs_path(config["md5_hex_path"])):
                open(get_abs_path(config["md5_hex_path"]), "w", encoding="utf-8").close()
                return False
            with open(get_abs_path(config["md5_hex_path"]), "r", encoding="utf-8") as f:
                for line in f.readlines():
                    line = line.strip()
                    if line == md5_for_check:
                        return True
                return False

        # 存储MD5
        def save_md5_hex(md5_for_check: str):
            with open(get_abs_path(config["md5_hex_path"]), "a", encoding="utf-8") as f:
                f.write(md5_for_check + "\n")

        def attach_file_metadata(documents: list[Document], read_path: str, file_md5: str) -> list[Document]:
            filename = os.path.basename(read_path)
            indexed_at = datetime.now().isoformat(timespec="seconds")
            for doc in documents:
                doc.metadata = {
                    **doc.metadata,
                    "md5": file_md5,
                    "filename": filename,
                    "source": read_path,
                    "indexed_at": indexed_at,
                }
            return documents

        def get_file_documents(read_path: str):
            if read_path.endswith(".pdf"):
                return pdf_loader(read_path)
            elif read_path.endswith(".txt"):
                return txt_loader(read_path)
            elif read_path.endswith(".csv"):
                return csv_loader(read_path)
            elif read_path.endswith(".docx"):
                return docx_loader(read_path)
            elif read_path.endswith(".xlsx"):
                return excel_loader(read_path)
            return []

        allowed_files_path = listdir_with_allowed_type(
            get_abs_path(config["data_path"]),
            tuple(config["allow_knowledge_file_type"])
        )

        for path in allowed_files_path:
            md5_hex = get_file_md5_hex(path)
            if not md5_hex:
                logger.warning(f"[加载知识库]{path}无法计算MD5，跳过")
                continue
            if check_md5_hex(md5_hex):
                logger.info(f"[加载知识库]文件{path}已经处理过,跳过")
                continue
            try:
                documents: list[Document] = get_file_documents(path)
                if not documents:
                    logger.warning(f"[加载知识库]{path}内没有有效文本内容，跳过")
                    continue

                documents = attach_file_metadata(documents, path, md5_hex)
                split_document: list[Document] = self.splitter.split_documents(documents)

                if not split_document:
                    logger.warning(f"[加载知识库]{path}分片后没有有效文本内容，跳过")
                    continue

                self.vector_store.add_documents(split_document)
                save_md5_hex(md5_hex)
                logger.info(f"[加载知识库]{path}内容加载成功")
            except Exception as e:
                logger.error(f"[加载知识库]{path}处理失败,错误信息：{str(e)}", exc_info=True)
                continue

    def delete_document_by_md5(self, file_md5):
        """根据文件MD5从向量库删除文档，并校验是否仍有残留。"""
        try:
            matched = self.vector_store.get(where={"md5": file_md5})
            ids = matched.get("ids", [])
            if not ids:
                logger.warning(f"[删除知识库]未找到MD5为{file_md5}的向量记录")
                return True

            self.vector_store.delete(ids=ids)

            remained = self.vector_store.get(where={"md5": file_md5})
            remained_ids = remained.get("ids", [])
            if remained_ids:
                logger.error(f"[删除知识库]MD5为{file_md5}的向量记录仍有残留：{len(remained_ids)}")
                return False

            logger.info(f"[删除知识库]MD5为{file_md5}的向量记录已删除：{len(ids)}")
            return True
        except Exception as e:
            logger.error(f"[删除知识库]按MD5删除失败：{str(e)}", exc_info=True)
            return False

    def delete_documents_by_filename(self, filename):
        """备用：按文件名删除"""
        try:
            matched = self.vector_store.get(where={"filename": filename})
            ids = matched.get("ids", [])
            if not ids:
                logger.warning(f"[删除知识库]未找到文件名为{filename}的向量记录")
                return True
            self.vector_store.delete(ids=ids)
            return True
        except Exception as e:
            logger.error(f"[删除知识库]按文件名删除失败：{str(e)}", exc_info=True)
            return False


if __name__ == '__main__':
    vs = VectorStoreService()
    vs.load_documents()
    retriever = vs.get_retriever()
    res = retriever.invoke("Agent有什么用")
    # res=retriever.invoke("如何使用大模型")
    for r in res:
        print(r.page_content)
        print("-" * 20)

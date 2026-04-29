from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from utils.logger_handler import logger
from model.factory import chat_model
from rag.vector_store import VectorStoreService
from utils.prompt_loader import load_rag_prompts, load_chat_prompts
from langchain_core.prompts import PromptTemplate


def print_prompt(prompt):
    """调试用：打印提示词模板内容"""
    print("=" * 20)
    print(prompt.to_string())
    print("=" * 20)
    return prompt




class RagService(object):
    """
    RAG 服务类
    提供两种工作模式：
    - chat：纯聊天模式，不检索文档
    - work：工作模式，检索文档后生成回答
    """

    def __init__(self):
        # 向量存储与检索器
        self.vector_store = VectorStoreService()
        self.retriever = self.vector_store.get_retriever()

        # 加载各类提示词模板

        self.chat_prompt_text = load_chat_prompts()
        self.chat_prompt_template = PromptTemplate.from_template(self.chat_prompt_text)

        self.work_prompt_text = load_rag_prompts()
        self.work_prompt_template = PromptTemplate.from_template(self.work_prompt_text)

        # 共享的大模型实例
        self.model = chat_model

        # 初始化两条链
        self.chat_chain = self._init_chat_chain()                  # 纯聊天链
        self.work_chain = self._init_work_chain()                  # 带检索的工作链



    def _init_chat_chain(self):
        """构建纯聊天链：模板 -> 打印(调试) -> 模型 -> 字符串解析"""
        chain = (
            self.chat_prompt_template
            | print_prompt
            | self.model
            | StrOutputParser()
        )
        return chain

    def _init_work_chain(self):
        """构建工作链（不包含检索，检索在调用时注入 context）"""
        chain = (
            self.work_prompt_template
            | print_prompt
            | self.model
            | StrOutputParser()
        )
        return chain

    # -------------------- 文档检索 --------------------
    def retriever_docs(self, query: str) -> list[Document]:
        """根据查询检索相关文档"""
        return self.retriever.invoke(query)

    def _build_context_from_docs(self, docs: list[Document]) -> str:
        """将检索到的文档列表拼接为上下文字符串"""
        context_blocks = []
        for i, doc in enumerate(docs, start=1):
            block = f"【参考资料{i}】:\n{doc.page_content}\n| 参考元数据: {doc.metadata}"
            context_blocks.append(block)
        return "\n\n".join(context_blocks)

    # -------------------- 工作模式内部调用 --------------------
    def _invoke_chat(self, input_text: str) -> str:
        """执行聊天链"""
        return self.chat_chain.invoke({"input": input_text})

    def _invoke_work(self, input_text: str) -> str:
        """执行工作链：先检索文档，再生成回答"""
        docs = self.retriever_docs(input_text)
        context = self._build_context_from_docs(docs)
        return self.work_chain.invoke({
            "input": input_text,
            "context": context
        })

    # -------------------- 统一调用入口 --------------------
    def invoke(self, input_data: dict) -> str:
        """
        统一调用入口，根据 mode 参数选择执行路径。
        :param input_data: 字典，需包含 "input" 字段，可选 "mode" 字段。
                           mode 可选值："chat", "work", （默认为 "work"）
        :return: 模型生成的回答字符串
        """
        query = input_data.get("input", "")
        mode = input_data.get("mode", "work").lower()

        if mode == "chat":
            logger.info(f"[模式] 直接使用聊天模式，输入: {query}")
            return self._invoke_chat(query)

        elif mode == "work":
            logger.info(f"[模式] 直接使用工作模式，输入: {query}")
            return self._invoke_work(query)

        else:
            logger.warning(f"[模式] 未知模式 '{mode}'，默认使用工作模式")
            return self._invoke_work(query)




# -------------------- 测试代码 --------------------
if __name__ == '__main__':
    rag = RagService()

    # # 测试 1：聊天模式
    # print("\n=== 测试聊天模式 ===")
    # response_chat = rag.invoke({"input": "中午好，学习好难啊", "mode": "chat"})
    # print("回答:", response_chat)
    #
    # 测试 2：工作模式（假设向量库中有相关文档）
    print("\n=== 测试工作模式 ===")
    response_work = rag.invoke({"input": "大模型的使用方法", "mode": "work"})
    print("回答:", response_work)

    # # 测试 3：自动模式
    # print("\n=== 测试自动模式 ===")
    # response_auto = rag.invoke({"input": "中午好啊，下午准备怎么度过？", "mode": "auto"})
    # print("回答:", response_auto)
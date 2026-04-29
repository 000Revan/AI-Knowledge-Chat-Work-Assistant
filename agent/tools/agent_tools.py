import json

from langchain_core.tools import tool
from model.factory import chat_model
from rag.rag_service import RagService
from utils.prompt_loader import load_model_select_prompts
from utils.logger_handler import logger
from langchain_tavily import TavilySearch

# 初始化 RAG 服务
rag_service = RagService()


@tool(description="当mode为auto时用模式判断工具，返回 chat 或 work")
def mode_select(input: str) -> str:
    """
    强制模式判断：自动判断用户问题是聊天还是工作
    返回固定结果：chat 或 work
    """
    model_select_prompt = load_model_select_prompts()

    response = chat_model.invoke(f"{model_select_prompt}\n用户问题：{input}")
    raw_content = response.content.strip()

    try:
        parsed = json.loads(raw_content)
        mode = parsed.get("mode", "").strip().lower()
    except json.JSONDecodeError:
        mode = raw_content.lower()

    if mode not in ("chat", "work"):
        logger.warning(f"[模式判断]模型返回无效模式：{raw_content}，默认使用 work")
        return "work"

    return mode


@tool(description="当mode为chat时用纯聊天模式，不进行任何知识库检索")
def chat_only(query:str):
    """纯聊天模式，不进行任何知识库检索"""
    print("="*20,"聊天调用")
    return rag_service.invoke({"input":query,"mode":"chat"})


@tool(description="当mode为work时用工作模式，进行知识库检索")
def rag_work(query:str):
    print("=" * 20, "工作调用")
    """工作模式：检索知识库并生成回答"""
    return rag_service.invoke({"input":query,"mode":"work"})


tavily=TavilySearch(
    max_results=3,
    topic="general",
    search_depth="basic",
    include_answer=False,
    include_raw_content=False,
    include_images=False,
    include_image_descriptions=False,
    include_favicon=False,
    include_usage=False,
)

@tool(description="仅在已调用过 `rag_work` 之后才可使用。用于搜索网络公开信息作为补充,且返回简洁的摘要列表。")
def web_search(query:str):
    print("=" * 20, "上网查询调用")
    """工作模式：上网搜索生成回答"""
    return tavily.invoke(query)

if __name__ == '__main__':
    print(web_search("蒸蚌是什么梗"))



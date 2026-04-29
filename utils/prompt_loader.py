# 提示词加载
from utils.path_tool import get_abs_path
from utils.config_handler import config
from utils.logger_handler import logger


def load_system_prompts():
    """
    加载系统提示词
    :return:系统提示词
    """
    try:
        system_prompt_path = get_abs_path(config["base_prompt_path"])
    except Exception as e:
        logger.error(f"[加载系统提示词]在yml配置中没有base_prompt_path配置项")
        return e

    try:
        return open(system_prompt_path, "r", encoding="utf-8").read()
    except Exception as e:
        logger.error(f"[加载系统提示词]解析系统提示词出错,{str(e)}")
        return e


def load_rag_prompts():
    """
    加载rag提示词
    :return: rag提示词
    """
    try:
        rag_prompt_path=get_abs_path(config["rag_summarize_prompt_path"])
    except Exception as e:
        logger.error(f"[加载rag提示词]在yml配置中没有rag_summarize_prompt_path配置项")
        raise e

    try:
        return open(rag_prompt_path,"r",encoding="utf-8").read()
    except Exception as e:
        logger.error(f"[加载rag提示词]解析rag提示词出错,{str(e)}")
        raise e



def load_model_select_prompts():
    """
    加载模型切换提示词
    :return:模型切换提示词
    """
    try:
        model_select_path = get_abs_path(config["model_select_prompt_path"])
    except Exception as e:
        logger.error(f"[加载模型切换提示词]在yml配置中没有model_select_prompt_path配置项")
        return e

    try:
        return open(model_select_path, "r", encoding="utf-8").read()
    except Exception as e:
        logger.error(f"[加载模型切换提示词]解析模型切换提示词出错,{str(e)}")
        return e



def load_chat_prompts():
    """
    加载聊天提示词
    :return:聊天提示词
    """
    try:
        chat_prompt_path = get_abs_path(config["chat_prompt_path"])
    except Exception as e:
        logger.error(f"[加载聊天提示词]在yml配置中没有chat_prompt_path配置项")
        return e

    try:
        return open(chat_prompt_path, "r", encoding="utf-8").read()
    except Exception as e:
        logger.error(f"[加载聊天提示词]解析聊天提示词出错,{str(e)}")
        return e

def load_work_prompts():
    """
    加载工作提示词
    :return:工作提示词
    """
    try:
        work_prompt_path = get_abs_path(config["work_prompt_path"])
    except Exception as e:
        logger.error(f"[加载工作提示词]在yml配置中没有work_prompt_path配置项")
        return e

    try:
        return open(work_prompt_path, "r", encoding="utf-8").read()
    except Exception as e:
        logger.error(f"[加载工作提示词]解析工作提示词出错,{str(e)}")
        return e

if __name__ == '__main__':
    # print(load_system_prompts())
    # print(load_rag_prompts())
    # print(load_model_select_prompts())
    # print(load_chat_prompts())
    print(load_work_prompts())

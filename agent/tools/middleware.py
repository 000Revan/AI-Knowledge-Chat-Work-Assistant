from langchain.agents import AgentState
from langchain.agents.middleware import wrap_tool_call, before_model
from langchain.tools.tool_node import ToolCallRequest
from typing import Callable
from langchain_core.messages import ToolMessage
from langgraph.runtime import Runtime
from langgraph.types import Command
from utils.logger_handler import logger



# 工具执行监控器
@wrap_tool_call
def monitor_tool(
        request: ToolCallRequest,  # 请求的数据封装
        handler: Callable[[ToolCallRequest], ToolMessage | Command],  # 执行的函数本身
)-> ToolMessage | Command:
    logger.info(f"[Tool monitor]执行工具：{request.tool_call['name']}")
    logger.info(f"[Tool monitor]传入的参数：{request.tool_call['args']}")
    try:
        result= handler(request)
        logger.info(f"[Tool monitor]工具{request.tool_call['name']}调用成功")

        #只要模型调用fill_context_for_report工具，监控器会记录该次会话为生成报告
        if request.tool_call["name"] == "fill_context_for_report":
            request.runtime.context['report']=True

        return result
    except Exception as e:
        logger.error(f"[Tool monitor]工具{request.tool_call['name']}调用失败,原因：{str(e)}")
        raise e

#模型监控  在模型执行前输出日志
@before_model
def log_before_model(
        state:AgentState,   #整个Agent智能体中的状态记录
        runtime:Runtime,    #记录了整个执行过程中的上下文信息
):
    logger.info(f"[log_before_model]即将调用模型，带有{len(state['messages'])}条消息。")
    logger.debug(f"[log_before_model]{type(state['messages'][-1]).__name__} | 消息列表：{state['messages'][-1].content.strip()}")

    return None





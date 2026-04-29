from langchain.agents import create_agent
from langchain_core.messages import AIMessage

from agent.tools.middleware import monitor_tool, log_before_model
from utils.prompt_loader import load_system_prompts
from model.factory import chat_model
from agent.tools.agent_tools import mode_select, chat_only, rag_work, web_search


class ReactAgent:
    def __init__(self):
        self.base_system_prompt = load_system_prompts()
        self.tools = [mode_select, chat_only, rag_work, web_search]
        self.agent = None
        self.last_actual_mode = None  # 记录上一次对话的实际模式

    def _build_system_prompt(self, mode: str) -> str:
        constraints = {
            "auto": """
【模式判断强制规则 - 必须严格遵守】
1. 你收到的第一条用户消息之前，会有一条系统消息明确告知当前模式为 'auto'。
2. 你必须首先调用 `mode_select` 工具，传入用户原始问题，获取返回的模式（'chat' 或 'work'）。
3. 在获得返回模式之前，严禁调用 `chat_only`、`rag_work`、`web_search` 中的任何一个。
4. 获得模式后，后续操作必须严格遵守对应模式的约束。
""",
            "chat": """
【聊天模式强制规则 - 必须严格遵守】
1. 当前模式为 'chat'，你只能调用 `chat_only` 工具回答用户。
2. 严禁调用 `rag_work`、`web_search`、`mode_select` 中的任何一个。
3. 回答时保持自然陪伴风格，不要检索外部知识或内部文档。
""",
            "work": """
【工作模式强制规则 - 必须严格遵守】
1. 当前模式为 'work'，你必须至少调用一次 `rag_work` 工具进行内部知识库检索。
2. 可以额外调用 `web_search` 获取网络补充信息。
3. 严禁调用 `mode_select`。
"""
        }
        return f"{self.base_system_prompt}\n\n{constraints.get(mode, '')}"

    def _build_messages(self, query: str, mode: str, history_messages: list[dict] | None = None) -> list[dict]:
        messages = [{"role": "system", "content": f"当前交互模式为: {mode}"}]
        if mode in ("chat", "work"):
            for message in history_messages or []:
                role = message.get("role")
                content = message.get("content")
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": query})
        return messages

    def execute_stream(self, query: str, mode: str = "auto", history_messages: list[dict] | None = None):
        if mode not in ("auto", "chat", "work"):
            mode = "auto"

        system_prompt = self._build_system_prompt(mode)
        self.agent = create_agent(
            model=chat_model,
            system_prompt=system_prompt,
            tools=self.tools,
            middleware=[monitor_tool, log_before_model],
        )

        messages = self._build_messages(query, mode, history_messages)

        print(f"[模式] 传入模式：{mode}")

        # 重置实际模式记录
        self.last_actual_mode = mode

        final_answer = ""

        for chunk in self.agent.stream(
            {"messages": messages},
            stream_mode="values",
            context={"report": False}
        ):
            latest_message = chunk["messages"][-1]

            # 尝试从工具调用中捕获实际模式（仅当当前模式为 auto 时）
            if mode == "auto" and hasattr(latest_message, "tool_calls"):
                for tool_call in latest_message.tool_calls:
                    if tool_call.get("name") == "mode_select":
                        # 工具返回结果会在后续的 ToolMessage 中出现
                        pass
            # 检查 ToolMessage 是否包含模式信息
            if hasattr(latest_message, "type") and latest_message.type == "tool":
                if latest_message.name == "mode_select":
                    # 假设工具返回内容为 "chat" 或 "work"
                    returned_mode = latest_message.content.strip().lower()
                    if returned_mode in ("chat", "work"):
                        self.last_actual_mode = returned_mode
                        print(f"[实际模式] 自动判定为：{self.last_actual_mode}")

            if not isinstance(latest_message, AIMessage):
                continue

            content = latest_message.content
            tool_calls = getattr(latest_message, "tool_calls", None)
            if content and not tool_calls:
                final_answer = content.strip()

        if final_answer:
            yield final_answer


if __name__ == '__main__':
    agent = ReactAgent()
    for chunk in agent.execute_stream("网上很火的大模型如何使用，帮我上网查查", mode="chat"):
        print(chunk, end="", flush=True)

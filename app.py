# app.py
import time
import streamlit as st
import os
from dotenv import load_dotenv

load_dotenv()

os.environ["HTTP_PROXY"] = ""
os.environ["HTTPS_PROXY"] = ""
os.environ["NO_PROXY"] = "*"
os.environ["http_proxy"] = ""
os.environ["https_proxy"] = ""

from agent.react_agent import ReactAgent
from utils.db_manager import (
    init_db,
    get_all_conversations,
    create_conversation,
    delete_conversation,
    get_messages_by_conversation,
    add_message,
    update_conversation,
)

# ==================== 页面初始化 ====================
st.set_page_config(
    page_title="AI智能小助手",
    page_icon="😎",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    [data-testid="stSidebarNav"] { display: none !important; }
    [data-testid="stSidebar"] { background-color: #f7f8fa; }
    .stButton button {
        border-radius: 12px !important;
        height: 48px !important;
        font-size: 16px !important;
        font-weight: 500;
        transition: all 0.2s ease;
    }
    .stButton button:hover {
        background-color: #e6f0ff !important;
        transform: translateY(-1px);
    }
</style>
""", unsafe_allow_html=True)

init_db()

# ==================== Session State 初始化 ====================
if "agent" not in st.session_state:
    st.session_state.agent = ReactAgent()

if "current_conv_id" not in st.session_state:
    st.session_state.current_conv_id = None

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversations" not in st.session_state:
    st.session_state.conversations = get_all_conversations()

if "mode_param" not in st.session_state:
    st.session_state.mode_param = "auto"

if "last_mode_param" not in st.session_state:
    st.session_state.last_mode_param = st.session_state.mode_param

# ==================== 侧边栏 ====================
st.title("智能聊天工作小助手")
st.divider()

with st.sidebar:
    st.markdown("## 📑 功能导航")
    if st.button("💬 AI对话聊天", use_container_width=True):
        st.switch_page("app.py")
    if st.button("📚 知识库管理", use_container_width=True):
        st.switch_page("pages/knowledge_management.py")

    st.divider()

    # ========== 模式选择下拉框 ==========
    mode_labels = ["自主模式", "聊天模式", "工作模式"]
    mode_values = ["auto", "chat", "work"]

    try:
        current_index = mode_values.index(st.session_state.mode_param)
    except ValueError:
        current_index = 0

    selected_label = st.selectbox(
        "选择运行模式",
        mode_labels,
        index=current_index,
        key=f"mode_select_widget_{st.session_state.current_conv_id or 'new'}_{st.session_state.mode_param}"
    )
    new_mode = mode_values[mode_labels.index(selected_label)]

    # 下拉框只修改当前网页模式，不直接修改会话记录。
    # 会话 mode 只在用户发送消息时按当前网页模式落库。
    if new_mode != st.session_state.mode_param:
        st.session_state.mode_param = new_mode

    st.write(f"当前模式：**{st.session_state.mode_param}**")

    if st.session_state.mode_param == "auto":
        st.info("✅ 已切换：自主模式（auto）")
    elif st.session_state.mode_param == "chat":
        st.info("✅ 已切换：聊天模式（chat）")
    elif st.session_state.mode_param == "work":
        st.info("✅ 已切换：工作模式（work）")

    st.divider()

    # ========== 会话管理区域 ==========
    st.markdown("## 💬 会话管理")

    if st.button("➕ 新建会话", use_container_width=True):
        st.session_state.mode_param = "auto"
        new_id = create_conversation(mode="auto")
        st.session_state.current_conv_id = new_id
        st.session_state.messages = []
        st.session_state.conversations = get_all_conversations()
        st.rerun()

    for conv in st.session_state.conversations:
        col1, col2 = st.columns([4, 1])
        with col1:
            button_type = "primary" if conv["id"] == st.session_state.current_conv_id else "secondary"
            if st.button(
                f"{conv['title']} ({conv['mode']})",
                key=f"conv_{conv['id']}",
                use_container_width=True,
                type=button_type
            ):
                # 切换会话：仅更新界面模式参数，不修改数据库会话 mode
                st.session_state.current_conv_id = conv["id"]
                st.session_state.messages = get_messages_by_conversation(conv["id"])
                st.session_state.mode_param = conv["mode"]  # 同步下拉框显示
                st.rerun()
        with col2:
            if st.button("🗑️", key=f"del_{conv['id']}"):
                delete_conversation(conv["id"])
                if st.session_state.current_conv_id == conv["id"]:
                    st.session_state.current_conv_id = None
                    st.session_state.messages = []
                st.session_state.conversations = get_all_conversations()
                st.rerun()

# ==================== 主页面区域 ====================
st.subheader("AI 智能对话")

for message in st.session_state.messages:
    st.chat_message(message["role"]).write(message["content"])

prompt = st.chat_input("请输入你的问题...")
if prompt:
    if not st.session_state.current_conv_id:
        new_id = create_conversation(mode=st.session_state.mode_param)
        st.session_state.current_conv_id = new_id
        st.session_state.conversations = get_all_conversations()
        title = prompt[:20] + ("..." if len(prompt) > 20 else "")
        update_conversation(new_id, title=title)
        st.session_state.conversations = get_all_conversations()

    # 发送消息时，才将当前网页模式同步为会话记录模式
    update_conversation(st.session_state.current_conv_id, mode=st.session_state.mode_param)
    st.session_state.conversations = get_all_conversations()

    # 记录用户消息
    add_message(st.session_state.current_conv_id, "user", prompt, actual_mode=st.session_state.mode_param)
    st.chat_message("user").write(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # 获取 Agent 回答：运行过程中可临时展示过程，结束后只保留最终回答
    with st.spinner("思考中..."):
        res_stream = st.session_state.agent.execute_stream(
            query=prompt,
            mode=st.session_state.mode_param,
        )

        def stream_with_capture(generator):
            for chunk in generator:
                for char in chunk:
                    time.sleep(0.01)
                    yield char

        assistant_placeholder = st.chat_message("assistant")
        full_response = assistant_placeholder.write_stream(stream_with_capture(res_stream))
        if isinstance(full_response, list):
            full_response = "".join(str(item) for item in full_response)
        else:
            full_response = str(full_response)

    # 保存 AI 回答，附带实际运行模式（由 agent 在流式过程中捕获）
    actual_mode = st.session_state.agent.last_actual_mode or st.session_state.mode_param
    add_message(st.session_state.current_conv_id, "assistant", full_response, actual_mode=actual_mode)
    st.session_state.messages.append({"role": "assistant", "content": full_response})

    st.session_state.conversations = get_all_conversations()
    st.rerun()

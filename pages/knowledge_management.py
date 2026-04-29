"""
知识库管理页面
优化：添加“确认上传”按钮，避免循环入库
删除功能完整保留
"""
import streamlit as st
import time
import os
from datetime import datetime
from utils.path_tool import get_abs_path
from rag.vector_store import VectorStoreService
from utils.file_handler import get_file_md5_hex

st.set_page_config(
    page_title="AI智能伴侣",
    page_icon="😎",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 样式
st.markdown("""
<style>
[data-testid="stSidebarNav"] {display: none !important;}
</style>
""", unsafe_allow_html=True)

# 初始化向量库（只初始化1次，不循环）
if "vs_service" not in st.session_state:
    st.session_state["vs_service"] = VectorStoreService()

st.title("知识库管理")

# 侧边栏不动
with st.sidebar:
    st.markdown("## 📑 功能导航")
    if st.button("💬 AI对话聊天", use_container_width=True):
        st.switch_page("app.py")
    if st.button("📚 知识库管理", use_container_width=True):
        st.rerun()

# ===================== 上传区域（修改：添加确认按钮） =====================
st.subheader("📤 上传知识库文件")
uploaded_files = st.file_uploader(
    "支持：pdf、txt、csv、docx、xlsx",
    type=["pdf", "txt", "csv", "docx", "xlsx"],
    accept_multiple_files=True,
    key="file_uploader"  # 固定key，便于状态管理
)

SAVE_DIR = get_abs_path("data/knowledge")
os.makedirs(SAVE_DIR, exist_ok=True)

# 只有存在上传文件时，才显示“确认上传”按钮
if uploaded_files:
    if st.button("✅ 确认上传到知识库", type="primary", use_container_width=True):
        with st.spinner("正在保存文件并入库..."):
            # 1. 保存所有文件到本地
            for file in uploaded_files:
                file_path = os.path.join(SAVE_DIR, file.name)
                with open(file_path, "wb") as f:
                    f.write(file.getbuffer())

            # 2. 调用原有的 load_documents() 方法进行向量入库
            st.session_state["vs_service"].load_documents()

        st.success("✅ 文件已成功入库！")
        # 清空上传组件状态（通过删除 session_state 中的 key）
        if "file_uploader" in st.session_state:
            del st.session_state["file_uploader"]
        time.sleep(1)
        st.rerun()  # 刷新页面，使上传组件清空

# ===================== 列表展示 + 删除功能（完全保留） =====================
st.divider()
st.subheader("📋 已入库文件")

md5_file_path = get_abs_path("data/md5.text")
file_list = []

if os.path.exists(md5_file_path):
    with open(md5_file_path, "r", encoding="utf-8") as f:
        md5_lines = [l.strip() for l in f if l.strip()]

    for filename in os.listdir(SAVE_DIR):
        fp = os.path.join(SAVE_DIR, filename)
        if not os.path.isfile(fp):
            continue

        current_md5 = get_file_md5_hex(fp)
        if current_md5 in md5_lines:
            mtime = os.path.getmtime(fp)
            dt = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
            file_list.append({
                "name": filename,
                "path": fp,
                "md5": current_md5,
                "time": dt,
                "mtime": mtime
            })

file_list = sorted(file_list, key=lambda x: x["mtime"], reverse=True)

if not file_list:
    st.info("暂无已入库文件")
else:
    for idx, item in enumerate(file_list):
        col1, col2, col3 = st.columns([6, 3, 2])
        with col1:
            st.write(f"📄 {item['name']}")
        with col2:
            st.write(f"⏰ {item['time']}")
        with col3:
            if st.button("🗑 删除", key=f"del_{idx}"):
                vs = st.session_state["vs_service"]

                # 1. 删除向量库
                vector_deleted = vs.delete_document_by_md5(item["md5"])
                if not vector_deleted:
                    st.error(f"向量库删除失败，已停止删除本地文件：{item['name']}")
                    st.stop()

                # 2. 删除本地文件
                if os.path.exists(item["path"]):
                    os.remove(item["path"])

                # 3. 删除MD5记录
                with open(md5_file_path, "r", encoding="utf-8") as f:
                    lines = [l.strip() for l in f if l.strip() != item["md5"]]
                with open(md5_file_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")

                st.success(f"已删除：{item['name']}")
                time.sleep(0.5)
                st.rerun()

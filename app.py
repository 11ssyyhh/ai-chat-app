import os

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

API_KEY = os.getenv("DEEPSEEK_API_KEY")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

st.set_page_config(
    page_title="我的 AI 助手",
    page_icon="🤖",
    layout="centered",
)

st.title("🤖 我的 AI 助手")
st.caption("使用 Python、Streamlit 和 DeepSeek API 构建")

if not API_KEY:
    st.error(
        "没有找到 DEEPSEEK_API_KEY。"
        "请检查项目根目录中的 .env 文件。"
    )
    st.stop()

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
)

SYSTEM_PROMPT = (
    "你是一名耐心、准确、友好的中文 AI 助手。"
    "请优先使用简体中文回答。"
    "回答应当清晰、有条理。"
    "如果你不确定答案，请明确说明，不要编造信息。"
)

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("设置")

    st.write(f"当前模型：`{MODEL}`")

    temperature = st.slider(
        "回答创造性",
        min_value=0.0,
        max_value=1.5,
        value=0.7,
        step=0.1,
        help="数值越低越稳定，数值越高越有创造性。",
    )

    if st.button("清空对话", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.warning("AI 可能会出错，重要信息请自行核实。")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("请输入你的问题……")

if prompt:
    prompt = prompt.strip()

    if len(prompt) > 4000:
        st.error("输入内容不能超过 4000 个字符。")
        st.stop()

    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt,
        }
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    api_messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        *st.session_state.messages,
    ]

    with st.chat_message("assistant"):
        try:
            with st.spinner("AI 正在思考……"):
                response = client.chat.completions.create(
                    model=MODEL,
                    messages=api_messages,
                    temperature=temperature,
                )

                answer = response.choices[0].message.content

            if not answer:
                answer = "AI 没有返回有效内容，请重新尝试。"

            st.markdown(answer)

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                }
            )

        except Exception as error:
            st.error("调用 AI 失败，请检查 API 配置和网络。")

            with st.expander("查看错误详情"):
                st.code(str(error))
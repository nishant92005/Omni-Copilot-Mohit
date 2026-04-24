from typing import Dict, List

import streamlit as st


def render_chat(messages: List[Dict[str, str]]) -> None:
    """
    Render chat history with Streamlit chat_message blocks.
    """
    for message in messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

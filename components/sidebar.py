from typing import Dict

import streamlit as st


def render_sidebar(gmail_connected: bool) -> Dict[str, bool]:
    """
    Render sidebar controls and return selected UI state.
    """
    with st.sidebar:
        st.subheader("Settings")
        connect_gmail = st.button("Connect Google", use_container_width=True)
        st.divider()

        st.header("Connected Apps")
        google_status = (
            "Google Workspace (Connected)"
            if gmail_connected
            else "Google Workspace (Not Connected)"
        )
        st.write(f"- {google_status}")
        st.write("- Gmail")
        st.write("- Google Docs")
        st.write("- Google Calendar / Meet")
        st.divider()

        clear_chat = st.button("Clear Chat History", use_container_width=True)

    return {"connect_gmail": connect_gmail, "clear_chat": clear_chat}

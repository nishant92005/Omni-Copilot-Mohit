import streamlit as st
from components.sidebar import render_sidebar
from components.chat_ui import render_chat_ui
from components.email_ui import render_email_ui

st.set_page_config(page_title="Omni Copilot", page_icon="🚀", layout="wide")

st.title("Omni Copilot Frontend")

# Global Settings & Verification
if "messages" not in st.session_state:
    st.session_state.messages = []
if "backend_url" not in st.session_state:
    st.session_state.backend_url = "http://localhost:8000"

# Render sidebar explicitly
render_sidebar()

# Using multiple tabs to segment views
tab1, tab2 = st.tabs(["AI Chat & Calendar", "📧 Emails"])

with tab1:
    render_chat_ui()

with tab2:
    render_email_ui()

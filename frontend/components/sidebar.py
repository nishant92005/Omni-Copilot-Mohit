import streamlit as st
import requests

def render_sidebar():
    with st.sidebar:
        st.header("Settings")
        st.write("Configure connection:")
        backend_url = st.text_input("Backend URL", value=st.session_state.backend_url)
        
        # update states
        if backend_url != st.session_state.backend_url:
            st.session_state.backend_url = backend_url
            
        if st.button("Check Backend Status"):
            try:
                res = requests.get(f"{st.session_state.backend_url}/")
                if res.status_code == 200:
                    st.success("Connected to API!")
                else:
                    st.error("Backend Error Status.")
            except Exception as e:
                st.error(f"Cannot reach backend: {e}")

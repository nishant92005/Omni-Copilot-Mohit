import streamlit as st
import requests

def render_chat_ui():
    st.subheader("Chat Interface")
    
    # Display historical chat messages mapped from session state
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
    # Persistent input box for querying AI module
    if prompt := st.chat_input("Ask me about emails, check your calendar, or general queries..."):
        # Append UI element visually immediately
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
            
        # Call backend for response
        with st.chat_message("assistant"):
            # Simple keyword router purely as ui level feature helper
            if "event" in prompt.lower() or "calendar" in prompt.lower():
                with st.spinner("Fetching calendar events..."):
                    try:
                        res = requests.get(f"{st.session_state.backend_url}/api/calendar/events", params={"limit": 5})
                        if res.status_code == 200:
                            events = res.json()
                            response_text = f"Found {len(events)} events:\n"
                            for e in events:
                                # Safe unpacking according to dummy service format
                                response_text += f"- **{e.get('summary')}** ({e.get('start', e.get('start_time'))})\n"
                            st.markdown(response_text)
                            st.session_state.messages.append({"role": "assistant", "content": response_text})
                        else:
                            st.error("Failed to fetch events from backend.")
                    except requests.exceptions.RequestException as e:
                        st.error(f"Backend call failed: {e}")
            else:
                with st.spinner("Thinking..."):
                    try:
                        res = requests.post(f"{st.session_state.backend_url}/api/ai/query", json={"prompt": prompt})
                        if res.status_code == 200:
                            data = res.json()
                            # API mapping expectation -> response
                            response_text = data.get("response", "No response retrieved.")
                            st.markdown(response_text)
                            st.session_state.messages.append({"role": "assistant", "content": response_text})
                        else:
                            st.error(f"Error querying AI backend: {res.status_code}")
                    except requests.exceptions.RequestException as e:
                        st.error(f"Backend connection failed: {e}")

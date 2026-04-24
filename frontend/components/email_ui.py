import streamlit as st
import requests

def render_email_ui():
    st.subheader("Email Inbox")
    
    # Simple form to pull emails over API layer
    if st.button("Fetch Latest Emails"):
        with st.spinner("Fetching emails remotely..."):
            try:
                res = requests.get(f"{st.session_state.backend_url}/api/gmail/emails", params={"limit": 5})
                if res.status_code == 200:
                    emails = res.json()
                    st.session_state.emails = emails
                else:
                    st.error("Failed to fetch emails via Backend")
            except Exception as e:
                st.error(f"Network Error: {e}")
                
    emails = st.session_state.get("emails", [])
    
    if not emails:
        st.info("No emails loaded yet.")
    
    for email in emails:
        # Standard placeholder dict maps from backend 
        email_id = email.get('id', 'unknown')
        snippet = email.get('snippet', 'No snippet')
        
        with st.expander(f"Email ID: {email_id}"):
            st.write(f"Snippet: {snippet}")
            
            # Action button connecting to ai routes for summarization / reply formatting
            if st.button(f"Generate Auto-Reply", key=f"reply_gen_{email_id}"):
                with st.spinner("Generating AI reply..."):
                    try:
                        res = requests.post(
                            f"{st.session_state.backend_url}/api/ai/generate_reply", 
                            json={"email_content": snippet}
                        )
                        if res.status_code == 200:
                            st.info(f"AI Suggestion: {res.json().get('reply', '')}")
                        else:
                            st.error("Failure making generate format api call mapping")
                    except Exception as e:
                        st.error(f"Communication error: {e}")

            st.markdown("---")
            st.write("Send a Quick Reply (Gmail Route):")
            with st.form(key=f"send_reply_{email_id}"):
                reply_body = st.text_area("Your Reply Context:")
                if st.form_submit_button("Send"):
                    with st.spinner("Calling sending protocol..."):
                        try:
                            # Hardcoded placeholder parameters required for robust dummy API
                            payload = {"to": "placeholder@example.com", "subject": "Re: Received Email", "body": reply_body}
                            res = requests.post(f"{st.session_state.backend_url}/api/gmail/send", json=payload)
                            if res.status_code == 200:
                                st.success("Forwarded mail to backend gateway successfully!")
                            else:
                                st.error("Failed to execute sending via email route.")
                        except Exception as e:
                            st.error(f"Connection Error: {e}")

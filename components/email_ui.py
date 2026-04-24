from typing import List, Optional

import streamlit as st

from models.email_model import Email


def render_email_list(emails: List[Email]) -> Optional[Email]:
    """
    Render fetched emails with Reply actions.
    Returns the selected email when a reply button is clicked.
    """
    st.subheader("Recent Emails")

    if not emails:
        st.info("No emails to display yet.")
        return None

    selected_email: Optional[Email] = None
    for index, email in enumerate(emails):
        with st.container(border=True):
            st.markdown(f"**From:** {email.sender}")
            st.markdown(f"**Subject:** {email.subject}")
            st.markdown(f"**Date:** {email.date}")
            st.markdown(f"**Snippet:** {email.snippet}")
            if st.button("Reply", key=f"reply_email_{index}"):
                selected_email = email

    return selected_email


def render_reply_editor(selected_email: Optional[Email], draft_text: str) -> str:
    """
    Render editable reply draft text area.
    """
    if not selected_email:
        return draft_text

    st.subheader("Reply Draft")
    st.caption(
        f"Replying to: {selected_email.sender} | Subject: {selected_email.subject}"
    )
    return st.text_area(
        "Edit your reply before sending",
        value=draft_text,
        height=180,
        key="reply_draft_text_area",
    )

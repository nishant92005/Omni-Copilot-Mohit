from typing import Dict

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from components.chat_ui import render_chat
from components.email_ui import render_email_list, render_reply_editor
from components.sidebar import render_sidebar
from components.workspace_ui import render_workspace_review
from config.settings import APP_ICON, APP_LAYOUT, APP_TITLE, GROQ_API_KEY, OPENAI_API_KEY
from models.email_model import Email
from services.ai_service import generate_email_reply, get_ai_response
from services.gmail_service import (
    authenticate_gmail,
    clear_email_cache,
    get_emails,
    is_gmail_connected,
    send_email,
)
from services.intent_service import detect_intent, detect_workflow
from services.memory_service import (
    init_memory_state,
    resolve_email_from_memory,
    set_last_intent,
    store_last_emails,
    store_selected_email,
)
from services.task_router_service import (
    apply_workspace_action,
    execute_workspace_actions,
    looks_like_workspace_request,
)
from services.voice_service import transcribe_audio
from services.workflow_service import execute_workflow
from utils.formatters import format_tagged_response


def init_session_state() -> None:
    """
    Initialize all persistent UI and chat state values.
    """
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "last_data_source" not in st.session_state:
        st.session_state.last_data_source = "General"
    if "gmail_connected" not in st.session_state:
        st.session_state.gmail_connected = is_gmail_connected()
    if "gmail_emails" not in st.session_state:
        st.session_state.gmail_emails = []
    if "reply_draft" not in st.session_state:
        st.session_state.reply_draft = ""
    if "deployment_notice_shown" not in st.session_state:
        st.session_state.deployment_notice_shown = False
    if "workspace_review_actions" not in st.session_state:
        st.session_state.workspace_review_actions = []
    if "workspace_apply_result" not in st.session_state:
        st.session_state.workspace_apply_result = ""
    if "voice_transcript" not in st.session_state:
        st.session_state.voice_transcript = ""
    if "voice_error" not in st.session_state:
        st.session_state.voice_error = ""
    init_memory_state()


def build_context_payload(user_text: str) -> Dict[str, object]:
    """
    Build context payload sent to AI service.
    """
    intent = detect_intent(user_text)
    set_last_intent(intent)
    data_source = "Emails" if intent == "email_summary" else "General"
    data_error = ""
    emails: list[Email] = st.session_state.last_emails

    if intent == "email_summary":
        referenced_email, memory_error = resolve_email_from_memory(user_text)
        if memory_error:
            data_error = memory_error
        elif referenced_email:
            emails = [referenced_email]
        elif not st.session_state.gmail_connected:
            data_error = "Google Workspace is not connected. Click 'Connect Google' to continue."
        elif not emails:
            with st.spinner("Fetching latest Gmail emails..."):
                gmail_data = get_emails(max_results=10)
            st.session_state.gmail_connected = bool(gmail_data.get("connected"))
            data_error = str(gmail_data.get("error") or "")
            emails = gmail_data.get("emails") or []
            st.session_state.gmail_emails = emails
            store_last_emails(emails)

    return {"data_source": data_source, "emails": emails, "data_error": data_error}


def process_user_message(user_text: str) -> None:
    """
    Add user message, request AI output, and append assistant response.
    """
    if not user_text.strip():
        return

    st.session_state.messages.append({"role": "user", "content": user_text})

    if looks_like_workspace_request(user_text):
        with st.spinner("Planning your Google Workspace task..."):
            task_result = execute_workspace_actions(user_text)

        response_lines = []
        summary = str(task_result.get("summary") or "").strip()
        previews = task_result.get("generated_previews") or []
        results = task_result.get("results") or []

        if summary:
            response_lines.append(summary)
        if previews:
            response_lines.append("### Generated Output")
            response_lines.extend(previews)
        if results:
            response_lines.append("### Execution Result")
            response_lines.extend(results)

        st.session_state.workspace_review_actions = task_result.get("review_actions") or []
        st.session_state.workspace_apply_result = ""

        assistant_text = "\n\n".join(response_lines) if response_lines else "No workspace action was generated."
        tagged_response = format_tagged_response("Workspace", assistant_text)
        st.session_state.messages.append({"role": "assistant", "content": tagged_response})
        st.session_state.last_data_source = "Workspace"
        return

    workflow_tasks = detect_workflow(user_text)

    if len(workflow_tasks) > 1:
        with st.status("Running multi-step workflow...", expanded=True) as status:
            workflow_result = execute_workflow(workflow_tasks, st.session_state.last_emails)
            for step in workflow_result["steps"]:
                status.write(step)
            for error in workflow_result["errors"]:
                status.write(f"Error: {error}")
            status.update(label="Workflow completed", state="complete")

        workflow_emails = workflow_result.get("emails") or []
        if workflow_emails:
            st.session_state.gmail_emails = workflow_emails
            store_last_emails(workflow_emails)

        summary_text = str(workflow_result.get("summary_text") or "").strip()
        reply_drafts = workflow_result.get("reply_drafts") or []
        errors = workflow_result.get("errors") or []

        response_lines = []
        if summary_text:
            response_lines.append("### Step 1: Summarizing emails")
            response_lines.append(summary_text)

        if reply_drafts:
            response_lines.append("### Step 2: Generating replies")
            for draft_item in reply_drafts:
                email = draft_item.get("email")
                draft = str(draft_item.get("draft") or "").strip()
                if isinstance(email, Email):
                    response_lines.append(
                        f"- **{email.subject}** ({email.sender})\n\n{draft}"
                    )
            if reply_drafts:
                first_email = reply_drafts[0].get("email")
                first_draft = str(reply_drafts[0].get("draft") or "").strip()
                if isinstance(first_email, Email):
                    store_selected_email(first_email)
                    st.session_state.reply_draft = first_draft

        if errors:
            response_lines.append("### Errors")
            response_lines.extend([f"- {error}" for error in errors])

        assistant_text = "\n\n".join(response_lines) if response_lines else "Workflow finished."
        tagged_response = format_tagged_response("Emails", assistant_text)
        st.session_state.messages.append({"role": "assistant", "content": tagged_response})
        st.session_state.last_data_source = "Emails"
        return

    context_payload = build_context_payload(user_text)

    if st.session_state.last_intent == "email_reply":
        referenced_email, memory_error = resolve_email_from_memory(user_text)
        if memory_error:
            assistant_text = memory_error
        elif referenced_email:
            store_selected_email(referenced_email)
            with st.spinner("Generating AI reply draft..."):
                st.session_state.reply_draft = generate_email_reply(referenced_email)
            assistant_text = "I generated a draft reply below. You can edit it before sending."
        else:
            assistant_text = "Please fetch emails first"
    elif context_payload["data_error"]:
        assistant_text = str(context_payload["data_error"])
    else:
        with st.spinner("Omni Copilot is thinking..."):
            assistant_text = get_ai_response(
                st.session_state.messages, context_payload["emails"]
            )

    tagged_response = format_tagged_response(context_payload["data_source"], assistant_text)
    st.session_state.messages.append({"role": "assistant", "content": tagged_response})
    st.session_state.last_data_source = context_payload["data_source"]


def refresh_gmail_emails() -> None:
    """
    Fetch latest Gmail emails and cache them in session state.
    """
    if not st.session_state.gmail_connected:
        st.warning("Google Workspace is not connected. Click 'Connect Google' to continue.")
        return

    with st.spinner("Fetching latest Gmail emails..."):
        gmail_data = get_emails(max_results=10)
    st.session_state.gmail_connected = bool(gmail_data.get("connected"))
    if gmail_data.get("error"):
        st.error(str(gmail_data["error"]))
        st.session_state.gmail_emails = []
        return

    emails = gmail_data.get("emails") or []
    st.session_state.gmail_emails = emails
    store_last_emails(emails)
    if emails:
        st.success(f"Loaded {len(emails)} emails.")
    else:
        st.info("No emails found.")


def main() -> None:
    """
    Main Streamlit app entry point.
    """
    st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON, layout=APP_LAYOUT)
    st.title(APP_TITLE)
    init_session_state()
    if not st.session_state.get("deployment_notice_shown"):
        try:
            has_streamlit_secret = "OPENAI_API_KEY" in st.secrets
        except StreamlitSecretNotFoundError:
            has_streamlit_secret = False

        if (
            not OPENAI_API_KEY
            and not GROQ_API_KEY
            and not has_streamlit_secret
            and not st.session_state.get("messages")
        ):
            st.info(
                "For Streamlit Cloud deployment, configure secrets in app settings "
                "(OPENAI_API_KEY or GROQ_API_KEY, GOOGLE_CLIENT_SECRET_FILE)."
            )
        st.session_state.deployment_notice_shown = True

    sidebar_state = render_sidebar(st.session_state.gmail_connected)

    if sidebar_state["connect_gmail"]:
        with st.spinner("Connecting to Google Workspace..."):
            connected, message = authenticate_gmail()
        st.session_state.gmail_connected = connected
        if connected:
            clear_email_cache()
            st.success(message)
            refresh_gmail_emails()
        else:
            st.error(message)

    if sidebar_state["clear_chat"]:
        st.session_state.messages = []
        st.session_state.last_data_source = "General"
        st.session_state.workspace_review_actions = []
        st.session_state.workspace_apply_result = ""
        st.session_state.voice_transcript = ""
        st.session_state.voice_error = ""
        st.rerun()

    st.divider()
    inbox_col, refresh_col = st.columns([3, 1])
    with inbox_col:
        st.subheader("Gmail Inbox")
    with refresh_col:
        if st.button("Refresh Emails"):
            refresh_gmail_emails()

    if not st.session_state.gmail_connected:
        st.info("Connect Google from the sidebar to use Gmail, Docs, Calendar, and Meet.")
    elif not st.session_state.gmail_emails:
        st.info("No emails found. Click 'Refresh Emails' to fetch your inbox.")
    else:
        selected_email = render_email_list(st.session_state.gmail_emails)
        if selected_email:
            store_selected_email(selected_email)
            with st.spinner("Generating AI reply draft..."):
                st.session_state.reply_draft = generate_email_reply(selected_email)

        if st.session_state.selected_email:
            updated_draft = render_reply_editor(
                st.session_state.selected_email, st.session_state.reply_draft
            )
            st.session_state.reply_draft = updated_draft

            send_col, cancel_col = st.columns(2)
            with send_col:
                if st.button("Send", use_container_width=True):
                    if not st.session_state.reply_draft.strip():
                        st.error("Reply cannot be empty.")
                    else:
                        email = st.session_state.selected_email
                        success, message = send_email(
                            to=email.sender,
                            subject=email.subject,
                            body=st.session_state.reply_draft,
                            thread_id=email.thread_id,
                        )
                        if success:
                            st.success(message)
                            store_selected_email(None)
                            st.session_state.reply_draft = ""
                            refresh_gmail_emails()
                        else:
                            st.error(message)
            with cancel_col:
                if st.button("Cancel", use_container_width=True):
                    store_selected_email(None)
                    st.session_state.reply_draft = ""
                    st.info("Reply draft discarded.")

    st.divider()
    render_chat(st.session_state.messages)
    st.caption(f"Current data source: `{st.session_state.last_data_source}`")

    ready_actions = render_workspace_review(st.session_state.workspace_review_actions)
    for action in ready_actions:
        result_message = apply_workspace_action(
            str(action.get("type") or ""),
            dict(action.get("parameters") or {}),
        )
        st.session_state.workspace_apply_result = result_message
        st.session_state.workspace_review_actions = [
            item for item in st.session_state.workspace_review_actions
            if int(item.get("index") or 0) != int(action.get("index") or -1)
        ]
        st.rerun()

    if st.session_state.workspace_apply_result:
        st.info(st.session_state.workspace_apply_result)

    st.divider()
    st.subheader("Speech to Text")
    st.caption("Record your voice, review the transcript, edit it if needed, and then send it.")

    voice_record_col, voice_send_col, voice_clear_col = st.columns([1, 1, 1])
    with voice_record_col:
        if st.button("Start Recording", use_container_width=True):
            with st.spinner("Listening... please speak now."):
                voice_result = transcribe_audio()
            st.session_state.voice_transcript = voice_result.get("transcript", "")
            st.session_state.voice_error = voice_result.get("error", "")
            st.rerun()

    transcript_value = st.text_area(
        "Transcript",
        value=st.session_state.voice_transcript,
        height=140,
        key="voice_transcript_editor",
        placeholder="Your speech will appear here after recording.",
    )
    st.session_state.voice_transcript = transcript_value

    if st.session_state.voice_error:
        st.warning(st.session_state.voice_error)

    with voice_send_col:
        if st.button("Send Transcript", use_container_width=True):
            if st.session_state.voice_transcript.strip():
                st.session_state.voice_error = ""
                process_user_message(st.session_state.voice_transcript.strip())
                st.session_state.voice_transcript = ""
                st.rerun()
            else:
                st.session_state.voice_error = "Please record or type some text before sending."
                st.rerun()

    with voice_clear_col:
        if st.button("Clear Transcript", use_container_width=True):
            st.session_state.voice_transcript = ""
            st.session_state.voice_error = ""
            st.rerun()

    typed_prompt = st.chat_input("Type your message...")
    if typed_prompt:
        process_user_message(typed_prompt)
        st.rerun()


if __name__ == "__main__":
    main()

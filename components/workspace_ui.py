from typing import Dict, List

import streamlit as st


def render_workspace_review(review_actions: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """
    Render editable review panels for generated email and docs actions.
    Returns actions ready to be applied.
    """
    ready_actions: List[Dict[str, object]] = []
    if not review_actions:
        return ready_actions

    st.subheader("Review Generated Workspace Content")

    for action in review_actions:
        action_type = str(action.get("type") or "")
        params = dict(action.get("parameters") or {})
        index = int(action.get("index") or 0)

        with st.container(border=True):
            st.caption(f"Action {index}: {action_type}")

            if action_type in {"gmail_draft", "gmail_send"}:
                params["to"] = st.text_input(
                    "Recipient",
                    value=str(params.get("to") or ""),
                    key=f"workspace_to_{index}",
                )
                params["subject"] = st.text_input(
                    "Subject",
                    value=str(params.get("subject") or ""),
                    key=f"workspace_subject_{index}",
                )
                params["body"] = st.text_area(
                    "Edit email before sending",
                    value=str(params.get("body") or ""),
                    height=220,
                    key=f"workspace_body_{index}",
                )
                button_label = "Send Email" if action_type == "gmail_send" else "Keep Draft"
            elif action_type in {"docs_create", "docs_write"}:
                params["title"] = st.text_input(
                    "Document Title",
                    value=str(params.get("title") or "AI Generated Notes"),
                    key=f"workspace_doc_title_{index}",
                )
                if action_type == "docs_write":
                    params["query"] = st.text_input(
                        "Document To Update",
                        value=str(params.get("query") or params.get("document_id") or params.get("title") or ""),
                        key=f"workspace_doc_query_{index}",
                        help="Enter the existing Google Doc name or document ID.",
                    )
                params["content"] = st.text_area(
                    "Edit document content",
                    value=str(params.get("content") or ""),
                    height=260,
                    key=f"workspace_doc_content_{index}",
                )
                button_label = "Create Google Doc" if action_type == "docs_create" else "Update Google Doc"
            else:
                continue

            if st.button(button_label, key=f"workspace_apply_{index}", use_container_width=True):
                ready_actions.append({"type": action_type, "parameters": params, "index": index})

    return ready_actions

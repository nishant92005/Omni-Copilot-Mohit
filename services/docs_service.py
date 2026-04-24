import re
from typing import Dict, Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from services.google_auth_service import load_google_credentials


def _extract_clean_text_and_bold_ranges(raw_text: str) -> tuple[str, list[tuple[int, int]]]:
    clean_chars: list[str] = []
    bold_ranges: list[tuple[int, int]] = []
    index = 0
    clean_index = 0
    in_bold = False
    bold_start = 0

    while index < len(raw_text):
        if raw_text.startswith("**", index):
            if in_bold:
                if bold_start < clean_index:
                    bold_ranges.append((bold_start, clean_index))
                in_bold = False
            else:
                in_bold = True
                bold_start = clean_index
            index += 2
            continue

        clean_chars.append(raw_text[index])
        clean_index += 1
        index += 1

    if in_bold and bold_start < clean_index:
        bold_ranges.append((bold_start, clean_index))

    return "".join(clean_chars).strip(), bold_ranges


def _build_formatted_insert_requests(content: str, insert_index: int, title: str = "") -> list[dict]:
    requests: list[dict] = []
    blocks: list[dict[str, object]] = []
    normalized_lines = content.splitlines() or [content]

    if title.strip():
        blocks.append({"raw_text": title.strip(), "style": "TITLE", "bullet": False})

    for raw_line in normalized_lines:
        stripped = raw_line.strip()
        if not stripped:
            blocks.append({"raw_text": "", "style": "NORMAL_TEXT", "bullet": False})
            continue

        style = "NORMAL_TEXT"
        bullet = False
        raw_text = stripped

        if stripped.startswith("### "):
            style = "HEADING_3"
            raw_text = stripped[4:].strip()
        elif stripped.startswith("## "):
            style = "HEADING_2"
            raw_text = stripped[3:].strip()
        elif stripped.startswith("# "):
            style = "HEADING_1"
            raw_text = stripped[2:].strip()
        elif re.match(r"^[-*]\s+", stripped):
            bullet = True
            raw_text = re.sub(r"^[-*]\s+", "", stripped, count=1)

        blocks.append({"raw_text": raw_text, "style": style, "bullet": bullet})

    rendered_blocks: list[dict[str, object]] = []
    full_text_parts: list[str] = []
    cursor = insert_index

    for block in blocks:
        raw_text = str(block.get("raw_text") or "")
        if not raw_text:
            full_text_parts.append("\n")
            cursor += 1
            continue

        clean_text, bold_ranges = _extract_clean_text_and_bold_ranges(raw_text)
        if not clean_text:
            full_text_parts.append("\n")
            cursor += 1
            continue

        start_index = cursor
        end_index = start_index + len(clean_text)
        rendered_blocks.append(
            {
                "start_index": start_index,
                "end_index": end_index,
                "paragraph_end_index": end_index + 1,
                "style": str(block.get("style") or "NORMAL_TEXT"),
                "bullet": bool(block.get("bullet")),
                "bold_ranges": bold_ranges,
            }
        )
        full_text_parts.append(clean_text + "\n")
        cursor = end_index + 1

    full_text = "".join(full_text_parts)
    if not full_text:
        return requests

    requests.append(
        {
            "insertText": {
                "location": {"index": insert_index},
                "text": full_text,
            }
        }
    )

    for block in rendered_blocks:
        requests.append(
            {
                "updateParagraphStyle": {
                    "range": {
                        "startIndex": int(block["start_index"]),
                        "endIndex": int(block["paragraph_end_index"]),
                    },
                    "paragraphStyle": {"namedStyleType": str(block["style"])},
                    "fields": "namedStyleType",
                }
            }
        )

        if bool(block["bullet"]):
            requests.append(
                {
                    "createParagraphBullets": {
                        "range": {
                            "startIndex": int(block["start_index"]),
                            "endIndex": int(block["paragraph_end_index"]),
                        },
                        "bulletPreset": "BULLET_DISC_CIRCLE_SQUARE",
                    }
                }
            )

        for start_offset, end_offset in list(block["bold_ranges"]):
            requests.append(
                {
                    "updateTextStyle": {
                        "range": {
                            "startIndex": int(block["start_index"]) + start_offset,
                            "endIndex": int(block["start_index"]) + end_offset,
                        },
                        "textStyle": {"bold": True},
                        "fields": "bold",
                    }
                }
            )

    return requests


def _extract_document_text(document: Dict[str, object]) -> str:
    lines: list[str] = []

    for block in document.get("body", {}).get("content", []):
        paragraph = block.get("paragraph")
        if not paragraph:
            continue

        chunk = ""
        for element in paragraph.get("elements", []):
            text_run = element.get("textRun")
            if text_run:
                chunk += text_run.get("content", "")

        if chunk.strip():
            lines.append(chunk.strip())

    return "\n".join(lines).strip()


def _get_document_end_index(document: Dict[str, object]) -> int:
    content_blocks = document.get("body", {}).get("content", [])
    if not content_blocks:
        return 1

    end_index = 1
    for block in content_blocks:
        block_end = int(block.get("endIndex") or 1)
        if block_end > end_index:
            end_index = block_end

    return max(end_index - 1, 1)


def _find_document_by_query(query: str) -> Optional[Dict[str, str]]:
    credentials, error = load_google_credentials(interactive=False)
    if error or not credentials or not query.strip():
        return None

    safe_query = query.replace("'", "\\'")
    try:
        drive_service = build("drive", "v3", credentials=credentials)
        response = (
            drive_service.files()
            .list(
                q=(
                    "mimeType='application/vnd.google-apps.document' "
                    f"and name contains '{safe_query}' and trashed=false"
                ),
                pageSize=1,
                fields="files(id, name, webViewLink)",
            )
            .execute()
        )
        files = response.get("files", [])
        return files[0] if files else None
    except Exception:
        return None


def create_document(title: str, content: str) -> Dict[str, object]:
    credentials, error = load_google_credentials(interactive=False)
    if error or not credentials:
        return {"ok": False, "error": error}

    try:
        docs_service = build("docs", "v1", credentials=credentials)
        document = docs_service.documents().create(body={"title": title.strip() or "Untitled"}).execute()
        document_id = document.get("documentId", "")

        if content.strip():
            body_title = title.strip()
            if content.lstrip().startswith("# "):
                body_title = ""
            docs_service.documents().batchUpdate(
                documentId=document_id,
                body={
                    "requests": _build_formatted_insert_requests(
                        content.strip(),
                        insert_index=1,
                        title=body_title,
                    )
                },
            ).execute()

        return {
            "ok": True,
            "document_id": document_id,
            "title": document.get("title", title),
            "content": content.strip(),
            "url": f"https://docs.google.com/document/d/{document_id}/edit",
        }
    except HttpError as error:
        return {"ok": False, "error": f"Docs API error: {error}"}
    except OSError:
        return {"ok": False, "error": "Network error while contacting Google Docs."}
    except Exception as error:
        return {"ok": False, "error": f"Unexpected Docs error: {error}"}


def read_document(document_id: str = "", query: str = "") -> Dict[str, object]:
    credentials, error = load_google_credentials(interactive=False)
    if error or not credentials:
        return {"ok": False, "error": error}

    target_id = document_id.strip()
    doc_meta = None
    if not target_id and query.strip():
        doc_meta = _find_document_by_query(query)
        if not doc_meta:
            return {"ok": False, "error": f"No Google Doc found for '{query}'."}
        target_id = doc_meta["id"]

    if not target_id:
        return {"ok": False, "error": "Please provide a document name or ID."}

    try:
        docs_service = build("docs", "v1", credentials=credentials)
        document = docs_service.documents().get(documentId=target_id).execute()
        content = _extract_document_text(document)

        return {
            "ok": True,
            "document_id": target_id,
            "title": document.get("title", doc_meta["name"] if doc_meta else "Document"),
            "content": content or "Document is empty.",
            "end_index": _get_document_end_index(document),
            "url": f"https://docs.google.com/document/d/{target_id}/edit",
        }
    except HttpError as error:
        return {"ok": False, "error": f"Docs API error: {error}"}
    except OSError:
        return {"ok": False, "error": "Network error while contacting Google Docs."}
    except Exception as error:
        return {"ok": False, "error": f"Unexpected Docs error: {error}"}


def append_to_document(content: str, document_id: str = "", query: str = "") -> Dict[str, object]:
    credentials, error = load_google_credentials(interactive=False)
    if error or not credentials:
        return {"ok": False, "error": error}

    target_id = document_id.strip()
    doc_meta = None
    if not target_id and query.strip():
        doc_meta = _find_document_by_query(query)

    if not target_id and doc_meta:
        target_id = doc_meta["id"]

    if not target_id:
        return create_document(query or "AI Notes", content)

    current_doc = read_document(document_id=target_id)
    if not current_doc.get("ok"):
        return current_doc

    try:
        docs_service = build("docs", "v1", credentials=credentials)
        existing_text = str(current_doc.get("content") or "")
        insert_at = int(current_doc.get("end_index") or 1)
        prefix = "\n\n" if existing_text and existing_text != "Document is empty." else ""
        docs_service.documents().batchUpdate(
            documentId=target_id,
            body={
                "requests": _build_formatted_insert_requests(
                    f"{prefix}{content.strip()}",
                    insert_index=insert_at,
                )
            },
        ).execute()

        return {
            "ok": True,
            "document_id": target_id,
            "title": current_doc.get("title", doc_meta["name"] if doc_meta else "Document"),
            "content": content.strip(),
            "url": f"https://docs.google.com/document/d/{target_id}/edit",
            "updated": True,
        }
    except HttpError as error:
        return {"ok": False, "error": f"Docs API error: {error}"}
    except OSError:
        return {"ok": False, "error": "Network error while contacting Google Docs."}
    except Exception as error:
        return {"ok": False, "error": f"Unexpected Docs error: {error}"}

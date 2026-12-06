import os
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import streamlit as st

API = os.getenv("RAG_API_URL", "http://localhost:8000")
HEADERS = {"X-API-Key": os.getenv("RAG_API_KEY", "")}

st.set_page_config(page_title="Arabic RAG", layout="wide")
st.markdown(
    """<style>
.stChatMessage p, .stChatMessage li { unicode-bidi: plaintext; text-align: start; }
</style>""",
    unsafe_allow_html=True,
)
st.session_state.setdefault("messages", [])


@st.cache_resource
def get_pool() -> ThreadPoolExecutor:
    return ThreadPoolExecutor(max_workers=2)


def post_query(collection: str, question: str) -> dict:
    """Runs in a worker thread: it must not call any st.* function."""
    try:
        r = httpx.post(
            f"{API}/collections/{collection}/query",
            json={"question": question},
            headers=HEADERS,
            timeout=300,
        )
        body = r.json() if r.content else {}
    except httpx.HTTPError:
        return {"error": "Cannot reach the API. Is it running?"}
    except ValueError:
        return {"error": "ردّ غير صالح من الـ API"}
    if r.status_code >= 400:
        return {"error": body.get("message", f"Request failed ({r.status_code})")}
    return body


def call(method: str, path: str, **kwargs):
    try:
        response = httpx.request(method, f"{API}{path}", timeout=300, headers=HEADERS, **kwargs)
    except httpx.HTTPError:
        st.error("Cannot reach the API. Is it running?")
        return None
    if response.status_code >= 400:
        detail = response.json() if response.content else {}
        st.error(detail.get("message", f"Request failed ({response.status_code})"))
        return None
    return response.json() if response.content else {}


def ingest_file(collection: str, name: str, data: bytes) -> tuple[int, dict]:
    try:
        r = httpx.post(
            f"{API}/collections/{collection}/documents",
            files={"file": (name, data)},
            headers=HEADERS,
            timeout=300,
        )
    except httpx.HTTPError:
        return 0, {"message": "تعذّر الوصول إلى الـ API"}
    try:
        body = r.json()
    except ValueError:
        body = {}
    return r.status_code, body


with st.sidebar:
    st.header("Documents")
    collection = st.text_input("Collection", value="default")
    uploads = st.file_uploader(
        "Upload", type=["pdf", "docx", "txt", "md"], accept_multiple_files=True
    )
    if uploads and st.button("Ingest"):
        progress = st.progress(0.0)
        for i, upload in enumerate(uploads, start=1):
            with st.spinner(f"{upload.name} ({i}/{len(uploads)})..."):
                code, body = ingest_file(collection, upload.name, upload.getvalue())
            if code == 201:
                st.success(f"✅ {upload.name}: تمت المعالجة (v{body['version']})")
            elif code == 409 and body.get("error") == "DuplicateDocumentError":
                st.info(f"ℹ️ {upload.name}: موجود مسبقاً وتمت معالجته من قبل")
            else:
                st.error(f"❌ {upload.name}: {body.get('message', f'فشل ({code})')}")
            progress.progress(i / len(uploads))
    docs = call("GET", f"/collections/{collection}/documents") or []
    for doc in docs:
        left, right = st.columns([4, 1])
        left.write(f"{doc['filename']} v{doc['version']} ({doc['status']})")
        if right.button("🗑️", key=doc["id"], help="حذف"):
            call("DELETE", f"/collections/{collection}/documents/{doc['id']}")
            st.rerun()

st.title("Ask your documents")
for m_i, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("data"):
            data = message["data"]
            if not data["grounded"]:
                st.warning("This answer could not be fully verified against the sources.")
            with st.expander(f"Sources ({len(data['sources'])})"):
                for s in data["sources"]:
                    page = f", page {s['page']}" if s["page"] else ""
                    st.markdown(f"**[{s['index']}] {s['filename']}{page}** (score {s['score']})")
                    st.text(s.get("excerpt") or s["text"])
                    if st.toggle("عرض النص الكامل", key=f"full_{m_i}_{s['index']}"):
                        st.text(s["text"])


def stop_search():
    st.session_state.pending = None
    st.session_state.messages.append({"role": "assistant", "content": "⏹ تم إيقاف البحث."})


pending = st.session_state.get("pending")

if pending is not None:
    with st.chat_message("assistant"):
        st.button("⏹ إيقاف البحث", on_click=stop_search, key="stop_search")
        status = st.empty()
        dots = 0
        while not pending.done():
            dots = dots % 3 + 1
            status.markdown("⏳ جارٍ البحث" + "." * dots)
            time.sleep(0.5)
        data = pending.result()
    st.session_state.pending = None
    if "error" in data:
        st.session_state.messages.append({"role": "assistant", "content": f"⚠️ {data['error']}"})
    else:
        st.session_state.messages.append(
            {"role": "assistant", "content": data["answer"], "data": data}
        )
    st.rerun()

if question := st.chat_input("Type your question", disabled=pending is not None):
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.pending = get_pool().submit(post_query, collection, question)
    st.rerun()

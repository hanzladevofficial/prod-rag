import streamlit as st
import requests
import time
import uuid
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.config import BACKEND_URL

st.set_page_config(
    page_title="RAG Q&A System",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
    <style>
    .main {
        padding: 2rem;
    }
    .stTabs [data-baseweb="tab-list"] button {
        font-size: 1.1rem;
    }
    .answer-box {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #0066cc;
    }
    .source-box {
        background-color: #f9f9f9;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #28a745;
        margin: 0.5rem 0;
    }
    </style>
""", unsafe_allow_html=True)

st.title("📚 RAG Q&A System")
st.markdown("**Upload a PDF and ask questions about its content**")

# Initialize session state
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "uploaded_files" not in st.session_state:
    st.session_state.uploaded_files = {}

if "qa_history" not in st.session_state:
    st.session_state.qa_history = []

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

# Sidebar for file upload and management
with st.sidebar:
    st.header("📄 Document Management")
    
    uploaded_file = st.file_uploader(
        "Upload a PDF file",
        type=["pdf"],
        key=f"pdf_uploader_{st.session_state.uploader_key}",
    )
    
    if uploaded_file is not None:
        file_id = str(uuid.uuid4())
        
        # Show upload progress
        with st.spinner("📤 Uploading and processing PDF..."):
            try:
                # Create form data for file upload
                files = {"file": (uploaded_file.name, uploaded_file.getbuffer(), "application/pdf")}
                data = {
                    "file_id": file_id,
                    "filename": uploaded_file.name,
                    "session_id": st.session_state.session_id,
                }
                
                response = requests.post(
                    f"{BACKEND_URL}/api/ingest",
                    files=files,
                    data=data,
                    timeout=300,
                )
                
                if response.status_code == 200:
                    result = response.json()
                    st.session_state.uploaded_files[file_id] = {
                        "filename": uploaded_file.name,
                        "file_id": file_id,
                        "status": "processing",
                        "timestamp": time.time(),
                    }
                    st.success(f"✅ File uploaded: {uploaded_file.name}")
                    st.info("📝 File is being processed. You can start asking questions!")
                    st.session_state.uploader_key += 1
                    st.rerun()  # Force Streamlit to re-run without the file
                else:
                    st.error(f"❌ Upload failed: {response.status_code}")
                    if response.text:
                        st.error(response.text)
                    st.session_state.uploader_key += 1
            except Exception as e:
                st.error(f"❌ Error uploading file: {str(e)}")
                st.session_state.uploader_key += 1
    
    # Show uploaded files
    if st.session_state.uploaded_files:
        st.subheader("📁 Uploaded Files")
        for file_id, file_info in st.session_state.uploaded_files.items():
            col1, col2 = st.columns([4, 1])
            with col1:
                status_emoji = "✅" if file_info["status"] == "completed" else "⏳"
                st.markdown(f"{status_emoji} {file_info['filename']}")
            with col2:
                if st.button("🗑️", key=f"delete_{file_id}", help="Delete file"):
                    # TODO: Delete file from backend
                    del st.session_state.uploaded_files[file_id]
                    st.rerun()
    
    st.divider()
    st.subheader("⚙️ Settings")
    chunk_size = st.slider("Chunk Size", min_value=256, max_value=2048, value=512, step=256)
    chunk_overlap = st.slider("Chunk Overlap", min_value=0, max_value=512, value=100, step=50)
    top_k = st.slider("Top K Results", min_value=1, max_value=10, value=3)

# Main content area
tab1, tab2 = st.tabs(["💬 Ask Questions", "📜 Chat History"])

with tab1:
    if not st.session_state.uploaded_files:
        st.info("👈 Please upload a PDF file from the sidebar to get started.")
    else:
        st.subheader("Ask a Question")
        
        question = st.text_area(
            "Your question:",
            placeholder="e.g., What is the main topic of this document?",
            height=100,
            label_visibility="collapsed",
        )
        
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            ask_button = st.button("🔍 Ask Question", use_container_width=True)
        
        with col2:
            clear_history = st.button("🗑️ Clear History", use_container_width=True)
        
        with col3:
            st.empty()
        
        if clear_history:
            st.session_state.qa_history = []
            st.rerun()
        
        if ask_button and question.strip():
            with st.spinner("🤔 Processing your question..."):
                try:
                    payload = {
                        "question": question,
                        "session_id": st.session_state.session_id,
                        "file_ids": list(st.session_state.uploaded_files.keys()),
                        "top_k": top_k,
                    }
                    
                    response = requests.post(
                        f"{BACKEND_URL}/api/query",
                        json=payload,
                        timeout=180,
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        answer = result.get("answer", "No answer found")
                        sources = result.get("sources", [])
                        
                        # Add to history
                        st.session_state.qa_history.append({
                            "question": question,
                            "answer": answer,
                            "sources": sources,
                            "timestamp": time.time(),
                        })
                        
                        # Display answer
                        st.markdown('<div class="answer-box">', unsafe_allow_html=True)
                        st.markdown("### 💡 Answer")
                        st.markdown(answer)
                        st.markdown('</div>', unsafe_allow_html=True)
                        
                        # Display sources
                        if sources:
                            st.markdown("### 📑 Sources")
                            for i, source in enumerate(sources, 1):
                                with st.markdown('<div class="source-box">', unsafe_allow_html=True):
                                    st.markdown(f"**Source {i}:** {source.get('file', 'Unknown')}")
                                    st.markdown(f"Page {source.get('page', 'N/A')} | Score: {source.get('score', 'N/A'):.2%}")
                                    st.markdown(f"```\n{source.get('text', '')[:500]}...\n```")
                                st.markdown('</div>', unsafe_allow_html=True)
                        else:
                            st.warning("⚠️ No relevant sources found for this question.")
                    else:
                        st.error(f"❌ Query failed: {response.status_code}")
                        if response.text:
                            st.error(response.text)
                
                except Exception as e:
                    st.error(f"❌ Error querying: {str(e)}")

with tab2:
    if st.session_state.qa_history:
        st.subheader("Chat History")
        
        for i, item in enumerate(reversed(st.session_state.qa_history), 1):
            with st.expander(f"Q{len(st.session_state.qa_history) - i + 1}: {item['question'][:60]}...", expanded=False):
                st.markdown("**Question:**")
                st.write(item["question"])
                
                st.markdown("**Answer:**")
                st.markdown(item["answer"])
                
                if item.get("sources"):
                    st.markdown("**Sources:**")
                    for source in item["sources"]:
                        st.markdown(f"- {source.get('file', 'Unknown')} (Page {source.get('page', 'N/A')})")
    else:
        st.info("No chat history yet. Ask a question to get started!")

# Footer
st.divider()
st.markdown(
    "<p style='text-align: center; color: gray;'>RAG Q&A System | Session ID: " +
    st.session_state.session_id[:8] + "...</p>",
    unsafe_allow_html=True,
)

"""
AI Tutor Web Interface using Streamlit.

This module provides a simple, teacher-friendly UI for:
1. Uploading and processing PDF textbooks.
2. Configuring teaching mode (Offline vs LLM).
3. Requesting lectures on specific topics.
"""

import streamlit as st
import os
import sys
from pathlib import Path
import tempfile

# Add parent directory to path to import modules
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except:
    pass

from vector_store.database import VectorDatabase
from vector_store.embeddings import EmbeddingGenerator
from teaching.rag_engine import RAGTeachingEngine
from ingestion.document_loader import DocumentLoader
from ingestion.text_processor import chunk_text
from ingestion.pdf_fingerprint import (
    compute_bytes_hash, 
    get_chroma_path_for_pdf, 
    pdf_embeddings_exist
)

# Page Config
st.set_page_config(
    page_title="AI Tutor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Session State ---
if 'processed_pdf' not in st.session_state:
    st.session_state.processed_pdf = False
if 'db_ready' not in st.session_state:
    st.session_state.db_ready = False
if 'pdf_hash' not in st.session_state:
    st.session_state.pdf_hash = None

# --- Sidebar Configuration ---
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/reading.png", width=80)
    st.title("Settings")
    
    st.header("Teaching Mode")
    teaching_mode = st.radio(
        "Select Mode:",
        ["OFFLINE", "LLM"],
        help="OFFLINE: Fast, free, no API. LLM: High quality, uses Ollama (local)."
    )
    
    st.divider()
    
    # LLM Provider selection (only shown in LLM mode)
    if teaching_mode == "LLM":
        llm_provider = st.selectbox(
            "LLM Provider:",
            ["ollama", "gemini", "openai"],
            index=0,  # Default to Ollama
            help="Ollama runs locally, Gemini/OpenAI require API keys"
        )
    else:
        llm_provider = "ollama"  # Default, not used in OFFLINE mode
    
    st.divider()
    
    # API Key check (only for non-Ollama providers)
    if llm_provider == "gemini":
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if api_key:
            st.success("✅ Gemini API Key found")
        else:
            st.warning("⚠️ No Gemini API Key found")
            if teaching_mode == "LLM":
                st.error("LLM mode with Gemini requires an API key!")
    elif llm_provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            st.success("✅ OpenAI API Key found")
        else:
            st.warning("⚠️ No OpenAI API Key found")
            if teaching_mode == "LLM":
                st.error("LLM mode with OpenAI requires an API key!")
    else:  # Ollama
        st.info("🦙 Using Ollama (local, no API key needed)")
    
    st.divider()
    st.info(
        "**System Status**\n"
        f"• Mode: {teaching_mode}\n"
        f"• LLM: {llm_provider}\n"
        f"• DB Ready: {'Yes' if st.session_state.db_ready else 'No'}"
    )

# --- Main Area ---
st.title("🎓 AI Tutor System")
st.markdown("Upload a textbook PDF and get instant lectures on any topic.")

# --- Tab 1: Upload & Process ---
tab1, tab2 = st.tabs(["📚 Textbook Upload", "🧑‍🏫 Teaching Room"])

with tab1:
    st.header("1. Upload Textbook")
    
    uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")
    
    if uploaded_file is not None:
        if st.button("Process PDF", type="primary"):
            with st.status("Processing Textbook...", expanded=True) as status:
                try:
                    # 1. Compute PDF hash for fingerprinting
                    st.write("🔍 Computing PDF fingerprint...")
                    pdf_bytes = uploaded_file.getvalue()
                    pdf_hash = compute_bytes_hash(pdf_bytes)
                    st.write(f"✓ PDF Hash: {pdf_hash[:16]}... (truncated)")
                    
                    # Store hash in session state
                    st.session_state.pdf_hash = pdf_hash
                    
                    # 2. Check if embeddings already exist
                    chroma_path = get_chroma_path_for_pdf(pdf_hash, base_dir="./data/chroma_db")
                    
                    if pdf_embeddings_exist(pdf_hash, base_dir="./data/chroma_db"):
                        # Embeddings exist - REUSE them!
                        st.success("✅ This PDF has been processed before!")
                        st.info(f"📦 Reusing existing embeddings from: {chroma_path}")
                        st.write("⚡ Skipping text extraction and embedding generation...")
                        
                        # Load existing database
                        db = VectorDatabase(
                            collection_name="ai_tutor_documents",
                            persist_directory=str(chroma_path)
                        )
                        
                        doc_count = db.get_document_count()
                        st.write(f"✓ Loaded {doc_count} existing document chunks")
                        
                        st.session_state.processed_pdf = True
                        st.session_state.db_ready = True
                        status.update(label="✅ Loaded Existing Embeddings!", state="complete", expanded=False)
                        st.balloons()
                        
                    else:
                        # New PDF - Generate embeddings
                        st.info("📝 New PDF detected. Generating embeddings...")
                        
                        # Save temp file
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
                            tmp_file.write(pdf_bytes)
                            tmp_path = tmp_file.name
                        
                        st.write("✓ PDF saved locally")
                        
                        # Load PDF
                        st.write("📖 Reading PDF content...")
                        loader = DocumentLoader()
                        text = loader.load_pdf(tmp_path)
                        st.write(f"✓ Loaded {len(text):,} characters")
                        
                        # Chunk
                        st.write("✂️ Chunking text...")
                        chunks = chunk_text(text, chunk_size=600, chunk_overlap=60)
                        st.write(f"✓ Created {len(chunks)} text chunks")
                        
                        # Embeddings (ONLY ONCE for new PDFs)
                        st.write("🧠 Generating embeddings (Gemini - ONE TIME ONLY)...")
                        generator = EmbeddingGenerator(provider="gemini")
                        embeddings = generator.generate_embeddings_batch(chunks)
                        st.write(f"✓ Generated {len(embeddings)} embeddings")
                        
                        # Filter successful embeddings
                        valid_chunks = []
                        valid_embeddings = []
                        for i, emb in enumerate(embeddings):
                            if emb and len(emb) > 0:
                                valid_chunks.append(chunks[i])
                                valid_embeddings.append(emb)
                        
                        if len(valid_chunks) < len(chunks):
                            st.warning(f"⚠️ Failed to generate embeddings for {len(chunks) - len(valid_chunks)} chunks. Proceeding with {len(valid_chunks)} valid chunks.")
                        
                        if not valid_chunks:
                            st.error("❌ Failed to generate any embeddings. Please check your API key and quotas.")
                            status.update(label="❌ Embedding Failed", state="error")
                            st.stop()

                        # Store in hash-based directory
                        st.write(f"💾 Storing in Vector Database at {chroma_path}...")
                        db = VectorDatabase(
                            collection_name="ai_tutor_documents",
                            persist_directory=str(chroma_path)
                        )
                        db.add_documents(valid_chunks, valid_embeddings)
                        st.write(f"✓ Saved {len(valid_chunks)} documents to ChromaDB")
                        
                        # Cleanup
                        os.unlink(tmp_path)
                        
                        st.session_state.processed_pdf = True
                        st.session_state.db_ready = True
                        status.update(label="✅ Processing Complete!", state="complete", expanded=False)
                        st.balloons()
                    
                except Exception as e:
                    st.error(f"Processing failed: {e}")
                    status.update(label="❌ Failed", state="error")

with tab2:
    st.header("2. Teaching Room")
    
    if not st.session_state.db_ready:
        st.warning("Please upload and process a textbook first in the 'Textbook Upload' tab.")
        st.stop()
    
    # Get the ChromaDB path based on the PDF hash
    if st.session_state.pdf_hash:
        chroma_path = get_chroma_path_for_pdf(st.session_state.pdf_hash, base_dir="./data/chroma_db")
    else:
        # Fallback: check if any hash-based directories exist
        base_path = Path("./data/chroma_db")
        if base_path.exists():
            hash_dirs = [d for d in base_path.iterdir() if d.is_dir()]
            if hash_dirs:
                # Use the most recent one
                chroma_path = max(hash_dirs, key=lambda d: d.stat().st_mtime)
                st.info(f"Using most recent database: {chroma_path.name[:16]}...")
            else:
                st.error("No processed PDFs found. Please upload a PDF first.")
                st.stop()
        else:
            st.error("No database found. Please upload a PDF first.")
            st.stop()
    
    # Initialize Engine
    try:
        db = VectorDatabase(
            collection_name="ai_tutor_documents",
            persist_directory=str(chroma_path)
        )
        embedder = EmbeddingGenerator(provider="gemini")
        
        # Initialize engine with selected mode and provider
        engine = RAGTeachingEngine(
            vector_database=db,
            embedding_generator=embedder,
            llm_provider=llm_provider,
            teaching_mode=teaching_mode,
            cache_dir="./lectures"
        )
    except Exception as e:
        st.error(f"Failed to initialize engine: {e}")
        st.stop()
        
    # Input
    col1, col2 = st.columns([3, 1])
    with col1:
        topic = st.text_input("Enter a topic to teach:", placeholder="e.g. Photosynthesis, Cellular Respiration")
    with col2:
        st.write("") # Spacer
        st.write("") # Spacer
        teach_btn = st.button("Start Lecture 🎓", type="primary", use_container_width=True)
    
    if teach_btn and topic:
        with st.spinner(f"Preparing lecture on '{topic}'..."):
            try:
                lecture_content = engine.teach(topic)
                
                # Display output
                st.subheader(f"Lecture: {topic.title()}")
                st.markdown(lecture_content)
                
                # Show source info
                if engine.teaching_mode == "OFFLINE":
                    st.caption("⚡ Offline Mode | 💾 Loaded from Database/Cache")
                else:
                    st.caption(f"🤖 LLM Mode ({llm_provider}/{engine.llm_model}) | 💾 Saved to Cache")
                    
            except Exception as e:
                st.error(f"An error occurred: {e}")

# Footer
st.markdown("---")
st.markdown("AI Tutor System | v2.0 | Built with Streamlit, Ollama, Gemini & ChromaDB")

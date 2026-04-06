"""
Senku – Autonomous AI Teacher Web Interface

A FULLY AUTONOMOUS AI TEACHER that teaches entire textbooks end-to-end.

Features:
- Upload PDF textbook
- Automatically extracts curriculum
- Teaches chapter-by-chapter without user input
- Human-like teacher speech
- Powered by advanced AI
"""

import streamlit as st
import os
import sys
from pathlib import Path
import tempfile
import time

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except:
    pass

from vector_store.database import VectorDatabase
from vector_store.embeddings import EmbeddingGenerator
from ingestion.document_loader import DocumentLoader
from ingestion.text_processor import chunk_text
from ingestion.pdf_fingerprint import (
    compute_bytes_hash,
    get_chroma_path_for_pdf,
    pdf_embeddings_exist
)
from ingestion.curriculum_extractor import CurriculumExtractor
from teaching.autonomous_teacher import AutonomousTeacher

# --- Helper Functions ---

def _render_lesson_with_bold(sentences: list, bold_index: int, lesson_number: int) -> str:
    """
    Render lesson text with one sentence in bold.
    
    Args:
        sentences: List of sentences
        bold_index: Index of sentence to render in bold (-1 for none)
        lesson_number: The lesson number for the header
    
    Returns:
        HTML string with formatted text
    """
    html_parts = [f'<div style="font-size: 18px; line-height: 1.8; padding: 20px; background-color: #f0f2f6; border-radius: 10px;">']
    html_parts.append(f'<h3 style="color: #1f77b4; margin-bottom: 20px;">Lesson {lesson_number}</h3>')
    
    for i, sentence in enumerate(sentences):
        if i == bold_index:
            # Current sentence - render in bold with dark text
            html_parts.append(f'<span style="font-weight: bold; font-size: 20px; color: #000000;">{sentence}</span> ')
        else:
            # Other sentences - render normally with dark text
            html_parts.append(f'<span style="color: #333333;">{sentence}</span> ')
    
    html_parts.append('</div>')
    return ''.join(html_parts)

# Page Config
st.set_page_config(
    page_title="Senku – Autonomous AI Teacher",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Session State ---
if 'pdf_processed' not in st.session_state:
    st.session_state.pdf_processed = False
if 'pdf_hash' not in st.session_state:
    st.session_state.pdf_hash = None
if 'curriculum' not in st.session_state:
    st.session_state.curriculum = None
if 'full_text' not in st.session_state:
    st.session_state.full_text = None
if 'chunks' not in st.session_state:
    st.session_state.chunks = None
if 'teaching_started' not in st.session_state:
    st.session_state.teaching_started = False
if 'current_lecture' not in st.session_state:
    st.session_state.current_lecture = ""
if 'voice_enabled' not in st.session_state:
    st.session_state.voice_enabled = True  # Default: voice ON
if 'speech_rate' not in st.session_state:
    st.session_state.speech_rate = 130  # Fixed: Slower for clarity
if 'voice_volume' not in st.session_state:
    st.session_state.voice_volume = 1.0  # Fixed: Maximum volume

# --- Sidebar ---
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/artificial-intelligence.png", width=80)
    st.title("Autonomous Teacher")
    
    st.divider()
    
    # Senku Status
    st.subheader("🧠 Senku Status")
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            st.success("✅ Senku is ready")
        else:
            st.error("❌ Senku error")
    except:
        st.error("❌ Senku is not running")
        st.info("Start backend service: `ollama serve`")
    
    st.divider()
    
    # Voice Settings
    st.subheader("🔊 Voice Settings")
    
    st.session_state.voice_enabled = st.checkbox(
        "Enable AI Teacher Voice",
        value=st.session_state.voice_enabled,
        help="AI teacher will speak lessons aloud",
        disabled=st.session_state.teaching_started  # Disable during teaching
    )
    
    if st.session_state.voice_enabled:
        st.info(
            "**Voice Configuration**\n"
            "• Speech Rate: 130 WPM (optimized for clarity)\n"
            "• Volume: Maximum (100%)\n"
            "• Voice: Female (system default)"
        )
    
    # Show warning if teaching is active
    if st.session_state.teaching_started:
        st.warning("⚠️ Voice settings locked during teaching")
    
    st.divider()
    
    # System Status
    st.info(
        "**System Status**\n"
        f"• PDF Processed: {'Yes' if st.session_state.pdf_processed else 'No'}\n"
        f"• Curriculum: {len(st.session_state.curriculum) if st.session_state.curriculum else 0} units\n"
        f"• Teaching: {'Active' if st.session_state.teaching_started else 'Ready'}\n"
        f"• Voice: {'🔊 ON' if st.session_state.voice_enabled else '🔇 OFF'}"
    )

# --- Main Area ---
st.title("🧠 Senku – Autonomous AI Teacher")
st.markdown("Upload a textbook and watch Senku teach the entire content automatically!")

# Tabs
tab1, tab2, tab3 = st.tabs(["📚 Upload Textbook", "📋 Curriculum", "🎓 Autonomous Teaching"])

# --- TAB 1: Upload Textbook ---
with tab1:
    st.header("Step 1: Upload Textbook PDF")
    
    uploaded_file = st.file_uploader("Choose a PDF textbook", type="pdf")
    
    if uploaded_file is not None:
        if st.button("Process Textbook", type="primary"):
            with st.status("Processing textbook...", expanded=True) as status:
                try:
                    # Compute PDF hash
                    st.write("🔍 Computing PDF fingerprint...")
                    pdf_bytes = uploaded_file.getvalue()
                    pdf_hash = compute_bytes_hash(pdf_bytes)
                    st.write(f"✓ PDF Hash: {pdf_hash[:16]}...")
                    
                    st.session_state.pdf_hash = pdf_hash
                    chroma_path = get_chroma_path_for_pdf(pdf_hash, base_dir="./data/chroma_db")
                    
                    # Check if embeddings exist
                    if pdf_embeddings_exist(pdf_hash, base_dir="./data/chroma_db"):
                        st.success("✅ This PDF was processed before!")
                        st.info(f"📦 Reusing embeddings from: {chroma_path}")
                        
                        # Load existing database
                        db = VectorDatabase(
                            collection_name="ai_tutor_documents",
                            persist_directory=str(chroma_path)
                        )
                        
                        st.write(f"✓ Loaded {db.get_document_count()} chunks")
                        
                        # Still need to extract text for curriculum
                        st.write("📖 Extracting text for curriculum analysis...")
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
                            tmp_file.write(pdf_bytes)
                            tmp_path = tmp_file.name
                        
                        loader = DocumentLoader()
                        full_text = loader.load_pdf(tmp_path)
                        os.unlink(tmp_path)
                        
                        st.session_state.full_text = full_text
                        
                    else:
                        # New PDF - full processing
                        st.info("📝 New PDF detected. Processing...")
                        
                        # Save temp file
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
                            tmp_file.write(pdf_bytes)
                            tmp_path = tmp_file.name
                        
                        # Load PDF
                        st.write("📖 Extracting text...")
                        loader = DocumentLoader()
                        full_text = loader.load_pdf(tmp_path)
                        st.write(f"✓ Extracted {len(full_text):,} characters")
                        
                        st.session_state.full_text = full_text
                        
                        # Chunk text
                        st.write("✂️ Chunking text...")
                        chunks = chunk_text(full_text, chunk_size=600, chunk_overlap=60)
                        st.write(f"✓ Created {len(chunks)} chunks")
                        
                        st.session_state.chunks = chunks
                        
                        # Generate embeddings
                        st.write("🧠 Generating embeddings...")
                        generator = EmbeddingGenerator(provider="gemini")
                        embeddings = generator.generate_embeddings_batch(chunks)
                        
                        # Filter valid embeddings
                        valid_chunks = []
                        valid_embeddings = []
                        for i, emb in enumerate(embeddings):
                            if emb and len(emb) > 0:
                                valid_chunks.append(chunks[i])
                                valid_embeddings.append(emb)
                        
                        if not valid_chunks:
                            st.error("❌ Failed to generate embeddings")
                            status.update(label="❌ Failed", state="error")
                            st.stop()
                        
                        st.write(f"✓ Generated {len(valid_embeddings)} embeddings")
                        
                        # Store in database
                        st.write(f"💾 Storing in database at {chroma_path}...")
                        db = VectorDatabase(
                            collection_name="ai_tutor_documents",
                            persist_directory=str(chroma_path)
                        )
                        db.add_documents(valid_chunks, valid_embeddings)
                        
                        os.unlink(tmp_path)
                    
                    # Extract curriculum
                    st.write("📋 Extracting curriculum...")
                    extractor = CurriculumExtractor()
                    curriculum = extractor.extract_curriculum(
                        st.session_state.full_text,
                        st.session_state.chunks if st.session_state.chunks else None
                    )
                    
                    st.session_state.curriculum = curriculum
                    st.write(f"✓ Found {len(curriculum)} teaching units")
                    
                    st.session_state.pdf_processed = True
                    status.update(label="✅ Processing Complete!", state="complete", expanded=False)
                    st.balloons()
                    
                except Exception as e:
                    st.error(f"Processing failed: {e}")
                    status.update(label="❌ Failed", state="error")

# --- TAB 2: Curriculum ---
with tab2:
    st.header("Step 2: Review Curriculum")
    
    if not st.session_state.pdf_processed:
        st.warning("Please upload and process a textbook first.")
    else:
        if st.session_state.curriculum:
            st.success(f" Curriculum extracted: {len(st.session_state.curriculum)} teaching units")
            
            st.markdown("### Teaching Units:")
            
            for i, unit in enumerate(st.session_state.curriculum, 1):
                icon = "📖" if unit['type'] == 'chapter' else "📝"
                st.markdown(f"{icon} **{i}.** {unit['title']}")
            
            st.divider()
            st.info("The AI Teacher will teach these units sequentially in autonomous mode.")
        else:
            st.warning("No curriculum found. Please reprocess the PDF.")

# --- TAB 3: Autonomous Teaching ---
with tab3:
    st.header("Step 3: Start Autonomous Teaching")
    
    if not st.session_state.pdf_processed or not st.session_state.curriculum:
        st.warning("Please upload a textbook and extract curriculum first.")
    else:
        st.success(f"Ready to teach {len(st.session_state.curriculum)} units autonomously!")
        
        if st.button("🎓 Start Autonomous Teaching", type="primary", disabled=st.session_state.teaching_started):
            st.session_state.teaching_started = True
            
            # Initialize components
            chroma_path = get_chroma_path_for_pdf(st.session_state.pdf_hash, base_dir="./data/chroma_db")
            db = VectorDatabase(
                collection_name="ai_tutor_documents",
                persist_directory=str(chroma_path)
            )
            embedder = EmbeddingGenerator(provider="gemini")
            
            # Create autonomous teacher
            teacher = AutonomousTeacher(
                vector_database=db,
                embedding_generator=embedder,
                curriculum=st.session_state.curriculum,
                pdf_hash=st.session_state.pdf_hash,
                ollama_model="mistral"
            )
            
            if st.session_state.voice_enabled:
                try:
                    teacher.enable_voice(
                        rate=st.session_state.speech_rate,
                        volume=st.session_state.voice_volume,
                        voice_gender="male" 
                    )
                    st.info(f"Voice enabled: {st.session_state.speech_rate} WPM, Volume {int(st.session_state.voice_volume * 100)}%")
                except Exception as e:
                    st.warning(f" Could not enable voice: {e}")
                    st.info("Teaching will continue without voice output")
            
            # Teaching container
            st.markdown("---")
            st.subheader("🎓 Live Teaching Session")
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            lesson_text_container = st.empty()
            
            # Track current state
            current_sentences = []
            current_bold_index = -1
            
            # Teach entire curriculum with highlighting
            for progress in teacher.teach_entire_curriculum_with_highlighting():
                event_type = progress['type']
                unit_num = progress['unit_number']
                total = len(st.session_state.curriculum)
                unit_title = progress['unit_title']
                lecture = progress['lecture']
                sentences = progress.get('sentences', [])
                
                # Update progress bar
                progress_bar.progress(unit_num / total)
                status_text.markdown(f"**Teaching:** Lesson {unit_num}/{total} - {unit_title}")
                
                if event_type == 'lesson_start':
                    # Store sentences for this lesson
                    current_sentences = sentences
                    current_bold_index = -1
                    
                    # Display full lesson text (all sentences, none bold yet)
                    lesson_html = _render_lesson_with_bold(
                        sentences, 
                        bold_index=-1,
                        lesson_number=unit_num
                    )
                    lesson_text_container.markdown(lesson_html, unsafe_allow_html=True)
                
                elif event_type == 'sentence_start':
                    # Update to show current sentence in bold
                    sentence_idx = progress['sentence_index']
                    current_bold_index = sentence_idx
                    
                    lesson_html = _render_lesson_with_bold(
                        current_sentences,
                        bold_index=current_bold_index,
                        lesson_number=unit_num
                    )
                    lesson_text_container.markdown(lesson_html, unsafe_allow_html=True)
                
                elif event_type == 'sentence_end':
                    # Remove bold from current sentence
                    current_bold_index = -1
                    
                    lesson_html = _render_lesson_with_bold(
                        current_sentences,
                        bold_index=current_bold_index,
                        lesson_number=unit_num
                    )
                    lesson_text_container.markdown(lesson_html, unsafe_allow_html=True)
                
                elif event_type == 'lesson_end':
                    # Keep final text visible
                    pass
            
            # Completion
            st.success("Autonomous teaching session complete!")
            st.balloons()
            st.session_state.teaching_started = False

# Footer
st.markdown("---")
st.markdown("Senku – Autonomous AI Teacher")

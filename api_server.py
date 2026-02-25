"""
Flask API Backend for Senku Modern UI

This module provides REST API endpoints for the modern web interface,
connecting it to the existing Senku autonomous teacher functionality.
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import sys
from pathlib import Path
import tempfile
import json
import logging
from werkzeug.utils import secure_filename

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Load environment variables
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

# Initialize Flask app
app = Flask(__name__, static_folder='web', static_url_path='')
CORS(app)

# Configure logging
logger = logging.getLogger(__name__)

# Configuration
UPLOAD_FOLDER = './data/uploads'
ALLOWED_EXTENSIONS = {'pdf'}
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Global state
app_state = {
    'current_teacher': None,
    'teaching_active': False,
    'teaching_stopped': False,  # Flag to stop teaching
    'teaching_paused': False,   # Flag to pause teaching
    'curriculum_cache': {}  # Cache curriculum by pdf_hash
}

def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_curriculum(pdf_hash, curriculum):
    """Save curriculum to JSON file."""
    curriculum_dir = Path('./data/curriculum')
    curriculum_dir.mkdir(parents=True, exist_ok=True)
    curriculum_file = curriculum_dir / f'{pdf_hash}.json'
    
    with open(curriculum_file, 'w', encoding='utf-8') as f:
        json.dump(curriculum, f, indent=2)
    
    # Also cache in memory
    app_state['curriculum_cache'][pdf_hash] = curriculum

def load_curriculum(pdf_hash):
    """Load curriculum from JSON file or cache."""
    # Check memory cache first
    if pdf_hash in app_state['curriculum_cache']:
        return app_state['curriculum_cache'][pdf_hash]
    
    # Try loading from file
    curriculum_file = Path('./data/curriculum') / f'{pdf_hash}.json'
    if curriculum_file.exists():
        with open(curriculum_file, 'r', encoding='utf-8') as f:
            curriculum = json.load(f)
            app_state['curriculum_cache'][pdf_hash] = curriculum
            return curriculum
    
    return None

# === ROUTES ===

@app.route('/')
def index():
    """Serve the main HTML page."""
    return send_from_directory('web', 'index.html')

@app.route('/api/status', methods=['GET'])
def get_status():
    """Get system status."""
    try:
        # Check if Ollama is running
        import requests
        ollama_status = False
        try:
            response = requests.get('http://localhost:11434/api/tags', timeout=2)
            ollama_status = response.status_code == 200
        except:
            pass
        
        return jsonify({
            'status': 'online',
            'ollama_running': ollama_status,
            'teaching_active': app_state['teaching_active']
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/process', methods=['POST'])
def process_textbook():
    """Process uploaded PDF textbook."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only PDF allowed'}), 400
    
    try:
        # Read file bytes
        pdf_bytes = file.read()
        
        def generate():
            """Generator for streaming progress updates."""
            try:
                # Step 1: Compute fingerprint
                yield f'data: {json.dumps({"step": "fingerprint", "progress": 10, "message": "Computing PDF fingerprint..."})}\n\n'
                
                pdf_hash = compute_bytes_hash(pdf_bytes)
                
                # Step 2: Check for existing embeddings
                yield f'data: {json.dumps({"step": "check", "progress": 20, "message": "Checking for existing embeddings..."})}\n\n'
                
                chroma_path = get_chroma_path_for_pdf(pdf_hash, base_dir='./data/chroma_db')
                
                if pdf_embeddings_exist(pdf_hash, base_dir='./data/chroma_db'):
                    # Embeddings exist - reuse them
                    yield f'data: {json.dumps({"step": "check", "progress": 40, "message": "Found existing embeddings! Reusing..."})}\n\n'
                    
                    db = VectorDatabase(
                        collection_name='ai_tutor_documents',
                        persist_directory=str(chroma_path)
                    )
                    
                    # Still need text for curriculum
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                        tmp_file.write(pdf_bytes)
                        tmp_path = tmp_file.name
                    
                    yield f'data: {json.dumps({"step": "extract", "progress": 50, "message": "Extracting text for curriculum..."})}\n\n'
                    
                    loader = DocumentLoader()
                    full_text = loader.load_pdf(tmp_path)
                    os.unlink(tmp_path)
                    
                    chunks = None
                    
                else:
                    # New PDF - full processing
                    yield f'data: {json.dumps({"step": "extract", "progress": 30, "message": "Extracting text from PDF..."})}\n\n'
                    
                    # Save temp file
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                        tmp_file.write(pdf_bytes)
                        tmp_path = tmp_file.name
                    
                    loader = DocumentLoader()
                    full_text = loader.load_pdf(tmp_path)
                    
                    # Step 3: Chunk text
                    yield f'data: {json.dumps({"step": "chunk", "progress": 40, "message": "Chunking text..."})}\n\n'
                    
                    chunks = chunk_text(full_text, chunk_size=600, chunk_overlap=60)
                    
                    # Step 4: Generate embeddings
                    yield f'data: {json.dumps({"step": "embed", "progress": 50, "message": "Generating embeddings (this may take a while)..."})}\n\n'
                    
                    generator = EmbeddingGenerator(provider='gemini')
                    embeddings = generator.generate_embeddings_batch(chunks)
                    
                    # Filter valid embeddings
                    valid_chunks = []
                    valid_embeddings = []
                    for i, emb in enumerate(embeddings):
                        if emb and len(emb) > 0:
                            valid_chunks.append(chunks[i])
                            valid_embeddings.append(emb)
                    
                    if not valid_chunks:
                        yield f'data: {json.dumps({"error": "Failed to generate embeddings"})}\n\n'
                        return
                    
                    # Step 5: Store in database
                    yield f'data: {json.dumps({"step": "store", "progress": 70, "message": "Storing in vector database..."})}\n\n'
                    
                    db = VectorDatabase(
                        collection_name='ai_tutor_documents',
                        persist_directory=str(chroma_path)
                    )
                    db.add_documents(valid_chunks, valid_embeddings)
                    
                    os.unlink(tmp_path)
                
                # Step 6: Extract curriculum
                yield f'data: {json.dumps({"step": "curriculum", "progress": 80, "message": "Extracting curriculum..."})}\n\n'
                
                extractor = CurriculumExtractor()
                curriculum = extractor.extract_curriculum(full_text, chunks)
                
                # Step 7: Enhance curriculum if quality is low
                yield f'data: {json.dumps({"step": "enhance", "progress": 90, "message": "Validating curriculum quality..."})}\n\n'
                
                from ingestion.curriculum_enhancer import CurriculumEnhancer
                enhancer = CurriculumEnhancer()
                curriculum = enhancer.enhance(curriculum, full_text, pdf_hash)
                
                # Save full curriculum for later teaching
                save_curriculum(pdf_hash, curriculum)
                
                # Convert curriculum to serializable format
                curriculum_data = [
                    {'title': unit['title'], 'type': unit['type']}
                    for unit in curriculum
                ]
                
                # Complete
                yield f'data: {json.dumps({"step": "curriculum", "progress": 100, "message": "Processing complete!", "curriculum": curriculum_data, "pdf_hash": pdf_hash})}\n\n'
                
            except Exception as e:
                yield f'data: {json.dumps({"error": str(e)})}\n\n'
        
        return app.response_class(generate(), mimetype='text/event-stream')
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/teach', methods=['POST'])
def start_teaching():
    """Start autonomous teaching session."""
    try:
        data = request.json
        pdf_hash = data.get('pdf_hash')
        voice_enabled = data.get('voice_enabled', True)
        
        if not pdf_hash:
            return jsonify({'error': 'PDF hash required'}), 400
        
        # IMPORTANT: Stop any existing teaching session first
        # This ensures we don't have multiple sessions running
        if app_state.get('teaching_active', False):
            print(f"⚠️ Stopping existing teaching session before starting new one...")
            app_state['teaching_stopped'] = True
            app_state['teaching_paused'] = False
            
            # Wait briefly for the old session to clean up
            import time
            time.sleep(0.5)
        
        # Get ChromaDB path
        chroma_path = get_chroma_path_for_pdf(pdf_hash, base_dir='./data/chroma_db')
        
        if not os.path.exists(chroma_path):
            return jsonify({'error': 'PDF not processed'}), 400
        
        # Initialize components
        db = VectorDatabase(
            collection_name='ai_tutor_documents',
            persist_directory=str(chroma_path)
        )
        embedder = EmbeddingGenerator(provider='gemini')
        
        # Load curriculum from storage
        curriculum = load_curriculum(pdf_hash)
        
        if not curriculum:
            return jsonify({'error': 'Curriculum not found. Please reprocess the PDF.'}), 400
        
        print(f"✅ Starting new teaching session for PDF: {pdf_hash}")
        print(f"📚 Curriculum has {len(curriculum)} units")
        
        # Clean up old generated audio files from previous sessions
        audio_dir = os.path.join(os.path.dirname(__file__), 'web', 'audio')
        if os.path.isdir(audio_dir):
            for f in os.listdir(audio_dir):
                if f.startswith('sentence_') and f.endswith('.wav'):
                    try:
                        os.unlink(os.path.join(audio_dir, f))
                    except Exception:
                        pass
            print(f"🧹 Cleaned old audio files from web/audio/")
        
        # Create autonomous teacher
        teacher = AutonomousTeacher(
            vector_database=db,
            embedding_generator=embedder,
            curriculum=curriculum,
            pdf_hash=pdf_hash,
            ollama_model='mistral'
        )
        
        # Enable voice if requested
        if voice_enabled:
            try:
                teacher.enable_voice(rate=130, volume=1.0, voice_gender='male')
            except Exception as e:
                print(f"Warning: Could not enable voice: {e}")
        
        # Update state with new teacher and reset flags
        app_state['current_teacher'] = teacher
        app_state['teaching_active'] = True
        app_state['teaching_stopped'] = False
        app_state['teaching_paused'] = False
        
        def generate():
            """Generator for streaming teaching updates."""
            try:
                import time
                for progress in teacher.teach_entire_curriculum_with_highlighting():
                    # Check if teaching was stopped
                    if app_state.get('teaching_stopped', False):
                        print("Teaching stopped by user")
                        yield f'data: {json.dumps({"type": "stopped", "message": "Teaching stopped by user"})}\n\n'
                        break
                    
                    # Handle pause
                    while app_state.get('teaching_paused', False):
                        time.sleep(0.5)  # Check every 500ms
                        if app_state.get('teaching_stopped', False):
                            print("Teaching stopped while paused")
                            yield f'data: {json.dumps({"type": "stopped", "message": "Teaching stopped"})}\n\n'
                            break
                    
                    # If stopped during pause, exit
                    if app_state.get('teaching_stopped', False):
                        break
                    
                    # Yield the progress update
                    yield f'data: {json.dumps(progress)}\n\n'
                
                app_state['teaching_active'] = False
                app_state['current_teacher'] = None
                app_state['teaching_stopped'] = False
                app_state['teaching_paused'] = False
                
            except Exception as e:
                print(f"Teaching error: {e}")
                yield f'data: {json.dumps({"error": str(e)})}\n\n'
                app_state['teaching_active'] = False
                app_state['current_teacher'] = None
                app_state['teaching_stopped'] = False
                app_state['teaching_paused'] = False
        
        return app.response_class(generate(), mimetype='text/event-stream')
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/teach/stop', methods=['POST'])
def stop_teaching():
    """Stop the current teaching session completely.
    
    HARD STOP for explicit "Stop Teaching" action:
    - Sets teaching_stopped flag (for API server loop)
    - Calls teacher.stop_teaching() (terminates Piper process)
    - Frontend receives stopped event when teaching ends
    
    CRITICAL DIFFERENCE from interrupt():
    - This is a HARD STOP that terminates Piper process
    - Use this for explicit "Stop Teaching" button
    - NOT for student interruptions (those should use soft pause)
    """
    try:
        app_state['teaching_stopped'] = True
        app_state['teaching_paused'] = False
        
        # CRITICAL: Call stop_teaching() for HARD STOP
        # This terminates Piper process and cleans up resources
        if app_state.get('current_teacher'):
            app_state['current_teacher'].stop_teaching()
            print("⏹️  Teaching session stopped (Piper process terminated)")
        
        return jsonify({'status': 'stopped'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@app.route('/api/teach/pause', methods=['POST'])
def pause_teaching():
    """Pause or resume the current teaching session.
    
    SOFT PAUSE implementation:
    - When pausing: Calls teacher.interrupt() to stop audio and set INTERRUPTED state
    - When resuming: Resets state to TEACHING to continue
    - Piper process stays alive throughout (no restart needed)
    """
    try:
        current_state = app_state.get('teaching_paused', False)
        new_state = not current_state
        
        # Get the teacher instance
        teacher = app_state.get('current_teacher')
        
        if new_state:  # Pausing
            app_state['teaching_paused'] = True
            if teacher:
                # Call interrupt() for soft pause (keeps Piper alive)
                teacher.interrupt()
                logger.info("🛑 Soft pause triggered via API")
            status = 'paused'
        else:  # Resuming
            app_state['teaching_paused'] = False
            if teacher:
                # Reset teaching state to continue
                from teaching.autonomous_teacher import TeachingState
                teacher.teaching_state = TeachingState.TEACHING
                
                # Reset wake-word debounce to allow next detection
                if teacher.wake_word_listener:
                    teacher.wake_word_listener.reset_debounce()
                
                logger.info("▶️  Resume triggered via API")
            status = 'resumed'
        
        return jsonify({'status': status, 'paused': app_state['teaching_paused']})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("Senku")
    print("=" * 60)
    print("\nStarting Flask server...")
    print("Frontend: http://localhost:5000")
    print("API: http://localhost:5000/api")
    print("\nPress Ctrl+C to stop\n")
    
    # BOOT ALL MODELS at app startup (before accepting requests)
    # This eliminates startup lag when a teaching session begins.
    # Loads: Whisper (CUDA), Silero VAD, Ollama warmup, Piper verification
    from core.model_boot_manager import boot_all_models
    boot_all_models()
    
    # Disable auto-reloader to prevent interruptions during teaching
    # use_reloader=False prevents Flask from restarting when files change
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True, use_reloader=False)

"""
Senku Unified Server - Main Entry Point

Combines:
- Session management (dashboards, scheduling)
- Teaching engine (Ollama, Piper TTS, PDF processing)
- Model boot at startup

Run: python server.py
"""

import json
import os
import sys
import threading
import time
import tempfile
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent))

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__, static_folder='web', static_url_path='')
CORS(app)

# ============================================================================
# GLOBAL JSON ERROR HANDLERS (ensure no HTML error pages)
# ============================================================================
@app.errorhandler(400)
def bad_request_error(error):
    response = jsonify({'success': False, 'message': 'Bad request', 'error': str(error)})
    response.headers['Content-Type'] = 'application/json'
    return response, 400

@app.errorhandler(404)
def not_found_error(error):
    # Only return JSON for API routes, let static files fall through
    if request.path.startswith('/api/'):
        response = jsonify({'success': False, 'message': 'Endpoint not found', 'error': str(error)})
        response.headers['Content-Type'] = 'application/json'
        return response, 404
    # For non-API routes, return the index.html for SPA routing
    return send_from_directory('web', 'index.html')

@app.errorhandler(405)
def method_not_allowed_error(error):
    response = jsonify({'success': False, 'message': 'Method not allowed', 'error': str(error)})
    response.headers['Content-Type'] = 'application/json'
    return response, 405

@app.errorhandler(500)
def internal_server_error(error):
    logger.error(f"Internal server error: {error}")
    response = jsonify({'success': False, 'message': 'Internal server error', 'error': str(error)})
    response.headers['Content-Type'] = 'application/json'
    return response, 500

@app.errorhandler(Exception)
def handle_exception(error):
    logger.error(f"Unhandled exception: {error}")
    import traceback
    traceback.print_exc()
    # Return JSON for API routes
    if request.path.startswith('/api/'):
        response = jsonify({'success': False, 'message': 'Server error', 'error': str(error)})
        response.headers['Content-Type'] = 'application/json'
        return response, 500
    # For non-API, return index.html
    return send_from_directory('web', 'index.html')

# ============================================================================
# CONFIGURATION
# ============================================================================
SENKU_ROOT = Path(__file__).resolve().parent
SESSIONS_DIR = SENKU_ROOT / 'sessions'
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_FOLDER = SENKU_ROOT / 'data' / 'uploads'
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
ALLOWED_EXTENSIONS = {'pdf'}
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
SCHEDULER_INTERVAL_SECONDS = 10  # Check every 10 seconds for faster transitions
PREPARING_BEFORE_MINUTES = 2  # Start PREPARING 2 minutes before scheduled time

# ============================================================================
# GLOBAL STATE
# ============================================================================
app_state = {
    'current_teacher': None,
    'teaching_active': False,
    'teaching_stopped': False,
    'teaching_paused': False,
    'curriculum_cache': {},
    'active_session_id': None,  # Track which session is currently teaching
    'preparing_session_id': None,  # Track which session is preparing
    'models_ready': False,  # Track if all models are loaded
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def _normalize_class_name(value: str) -> str:
    return (value or '').strip()


def _new_session_id() -> str:
    return f"session_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"


def _session_dir(session_id: str) -> Path:
    return SESSIONS_DIR / session_id


def _metadata_path(session_id: str) -> Path:
    return _session_dir(session_id) / 'metadata.json'


def _lecture_script_path(session_id: str) -> Path:
    return _session_dir(session_id) / 'lecture_script.json'


def _write_json(path: Path, payload: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as handle:
        json.dump(payload, handle, indent=2)


def _read_json(path: Path) -> Dict:
    with path.open('r', encoding='utf-8') as handle:
        return json.load(handle)


def _parse_datetime(date_str: str, time_str: str) -> datetime:
    """Parse date and time into datetime object."""
    return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")


def _parse_start_time(start_time: str) -> datetime:
    """Parse time string into datetime for today."""
    cleaned = (start_time or '').strip()
    time_formats = ['%H:%M', '%I:%M %p', '%I:%M%p', '%H:%M:%S']
    for fmt in time_formats:
        try:
            parsed_time = datetime.strptime(cleaned, fmt)
            now = datetime.now()
            return now.replace(hour=parsed_time.hour, minute=parsed_time.minute, second=0, microsecond=0)
        except ValueError:
            continue
    raise ValueError('Unsupported start_time format. Use HH:MM or HH:MM AM/PM')


def save_curriculum(pdf_hash, curriculum):
    """Save curriculum to JSON file."""
    curriculum_dir = SENKU_ROOT / 'data' / 'curriculum'
    curriculum_dir.mkdir(parents=True, exist_ok=True)
    curriculum_file = curriculum_dir / f'{pdf_hash}.json'
    with open(curriculum_file, 'w', encoding='utf-8') as f:
        json.dump(curriculum, f, indent=2)
    app_state['curriculum_cache'][pdf_hash] = curriculum


def load_curriculum(pdf_hash):
    """Load curriculum from JSON file or cache."""
    if pdf_hash in app_state['curriculum_cache']:
        return app_state['curriculum_cache'][pdf_hash]
    curriculum_file = SENKU_ROOT / 'data' / 'curriculum' / f'{pdf_hash}.json'
    if curriculum_file.exists():
        with open(curriculum_file, 'r', encoding='utf-8') as f:
            curriculum = json.load(f)
            app_state['curriculum_cache'][pdf_hash] = curriculum
            return curriculum
    return None


def _list_session_metadata() -> List[Dict]:
    """List all session metadata."""
    metadata_list = []
    if not SESSIONS_DIR.exists():
        return metadata_list
    for child in sorted(SESSIONS_DIR.iterdir()):
        if not child.is_dir():
            continue
        metadata_file = child / 'metadata.json'
        if metadata_file.exists():
            try:
                metadata = _read_json(metadata_file)
                metadata_list.append(metadata)
            except Exception:
                continue
    return metadata_list


def _start_session_live(session_id: str) -> Dict:
    """Mark session as live.

    GUARD: Never transition completed/cancelled sessions to live.
    """
    metadata_file = _metadata_path(session_id)
    if not metadata_file.exists():
        raise FileNotFoundError('Session not found')
    metadata = _read_json(metadata_file)

    # GUARD: Completed/cancelled sessions must NEVER become live again
    current_status = metadata.get('status')
    if current_status in ['completed', 'cancelled']:
        logger.warning(f"Blocked: Cannot transition {session_id} from {current_status} to live")
        return metadata  # Return unchanged

    metadata['status'] = 'live'
    metadata['started_at'] = datetime.now().isoformat()
    _write_json(metadata_file, metadata)
    print(f"Session LIVE: {session_id}")
    logger.info(f"Session LIVE: {session_id}")
    return metadata


def _prepare_session(session_id: str) -> Dict:
    """Mark session as preparing (2 min before start).

    GUARD: Never transition completed/cancelled sessions to preparing.
    """
    metadata_file = _metadata_path(session_id)
    if not metadata_file.exists():
        raise FileNotFoundError('Session not found')
    metadata = _read_json(metadata_file)

    # GUARD: Completed/cancelled sessions must NEVER become preparing again
    current_status = metadata.get('status')
    if current_status in ['completed', 'cancelled']:
        logger.warning(f"Blocked: Cannot transition {session_id} from {current_status} to preparing")
        return metadata  # Return unchanged

    metadata['status'] = 'preparing'
    metadata['preparing_at'] = datetime.now().isoformat()
    _write_json(metadata_file, metadata)
    print(f"Session PREPARING: {session_id}")
    logger.info(f"Session PREPARING: {session_id}")

    # Pre-initialize teaching engine for this session
    app_state['preparing_session_id'] = session_id
    _preload_session_curriculum(session_id, metadata)

    return metadata


def _preload_session_curriculum(session_id: str, metadata: Dict):
    """Pre-load PDF and curriculum for faster teaching start."""
    try:
        pdf_hash = metadata.get('pdfHash')
        if not pdf_hash:
            logger.warning(f"Session {session_id} has no PDF hash - skipping preload")
            return

        # Load curriculum into cache
        curriculum = load_curriculum(pdf_hash)
        if curriculum:
            logger.info(f"Pre-loaded curriculum for session {session_id} ({len(curriculum)} units)")
        else:
            logger.warning(f"Could not pre-load curriculum for session {session_id}")
    except Exception as e:
        logger.error(f"Error pre-loading session {session_id}: {e}")


def _complete_session(session_id: str, manual: bool = False) -> Dict:
    """Mark session as completed.

    Args:
        session_id: The session ID to complete
        manual: If True, marks as manually ended (prevents scheduler resurrection)
    """
    metadata_file = _metadata_path(session_id)
    if not metadata_file.exists():
        raise FileNotFoundError('Session not found')
    metadata = _read_json(metadata_file)

    # Already completed - just return
    if metadata.get('status') == 'completed':
        logger.info(f"Session {session_id} already completed")
        return metadata

    metadata['status'] = 'completed'
    metadata['completed_at'] = datetime.now().isoformat()
    if manual:
        metadata['ended_manually'] = True  # Flag to prevent resurrection
    _write_json(metadata_file, metadata)
    print(f"Session COMPLETED: {session_id} (manual={manual})")
    logger.info(f"Session COMPLETED: {session_id} (manual={manual})")
    return metadata


def _end_session(session_id: str) -> Dict:
    """End a live session explicitly (manual end).

    This is the definitive way to end a session. Once ended:
    - Status is set to 'completed'
    - 'ended_manually' flag is set to True
    - Session will NEVER become live again
    """
    metadata_file = _metadata_path(session_id)
    if not metadata_file.exists():
        raise FileNotFoundError('Session not found')

    metadata = _read_json(metadata_file)
    current_status = metadata.get('status')

    # Allow ending from live, preparing, or upcoming states
    if current_status in ['completed', 'cancelled']:
        logger.info(f"Session {session_id} already {current_status}")
        return metadata

    # Clear app_state if this session is active
    if app_state.get('active_session_id') == session_id:
        app_state['active_session_id'] = None
        app_state['teaching_active'] = False

    if app_state.get('preparing_session_id') == session_id:
        app_state['preparing_session_id'] = None

    return _complete_session(session_id, manual=True)


def _cancel_session(session_id: str) -> Dict:
    """Cancel an upcoming session."""
    metadata_file = _metadata_path(session_id)
    if not metadata_file.exists():
        raise FileNotFoundError('Session not found')
    metadata = _read_json(metadata_file)
    if metadata.get('status') not in ['upcoming', 'preparing']:
        raise ValueError('Can only cancel upcoming or preparing sessions')
    metadata['status'] = 'cancelled'
    metadata['cancelled_at'] = datetime.now().isoformat()
    _write_json(metadata_file, metadata)
    logger.info(f"Session CANCELLED: {session_id}")
    return metadata


# ============================================================================
# STATIC FILE ROUTES
# ============================================================================

@app.route('/')
def index():
    """Serve the main HTML page."""
    return send_from_directory('web', 'index.html')


@app.route('/audio/<path:filename>')
def serve_audio(filename):
    """Serve audio files from web/audio directory."""
    audio_dir = SENKU_ROOT / 'web' / 'audio'
    return send_from_directory(str(audio_dir), filename)


# ============================================================================
# STATUS & HEALTH
# ============================================================================

@app.route('/api/status', methods=['GET'])
def get_status():
    """Get system status including model boot status."""
    try:
        import requests
        ollama_status = False
        try:
            response = requests.get('http://localhost:11434/api/tags', timeout=2)
            ollama_status = response.status_code == 200
        except Exception:
            pass

        # Get model boot status
        model_status = {}
        try:
            from core.model_boot_manager import get_boot_manager
            manager = get_boot_manager()
            model_status = manager.get_status()
        except Exception:
            pass

        return jsonify({
            'status': 'online',
            'ollama_running': ollama_status,
            'models_ready': app_state.get('models_ready', False),
            'model_boot_status': model_status,
            'teaching_active': app_state['teaching_active'],
            'active_session_id': app_state['active_session_id'],
            'preparing_session_id': app_state.get('preparing_session_id')
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


# ============================================================================
# SESSION MANAGEMENT
# ============================================================================

@app.route('/api/sessions', methods=['GET', 'POST', 'OPTIONS'])
def sessions_handler():
    """Unified handler for GET (list) and POST (create) sessions."""
    # Handle OPTIONS preflight
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers['Content-Type'] = 'application/json'
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return response, 200

    # Handle GET - List sessions
    if request.method == 'GET':
        try:
            class_filter = _normalize_class_name(request.args.get('class', ''))
            sessions = _list_session_metadata()
            if class_filter:
                sessions = [
                    s for s in sessions
                    if _normalize_class_name(s.get('classId', s.get('class', ''))).lower() == class_filter.lower()
                ]
            response = jsonify({'success': True, 'sessions': sessions})
            response.headers['Content-Type'] = 'application/json'
            return response
        except Exception as e:
            logger.error(f"Get sessions error: {e}")
            response = jsonify({'success': False, 'message': str(e)})
            response.headers['Content-Type'] = 'application/json'
            return response, 500

    # Handle POST - Create session
    try:
        # Get form data
        title = request.form.get('title', '').strip()
        class_id = request.form.get('classId', '').strip()
        class_name = request.form.get('className', '').strip()
        teacher_id = request.form.get('teacherId', '').strip()
        teacher_name = request.form.get('teacherName', '').strip()
        scheduled_date = request.form.get('scheduledDate', '').strip()
        scheduled_time = request.form.get('scheduledTime', '').strip()
        duration_minutes = int(request.form.get('durationMinutes') or 45)
        notes = request.form.get('notes', '').strip()
        pdf_file = request.files.get('pdf')

        logger.info(f"[CREATE SESSION] title={title}, class={class_id}, date={scheduled_date}, time={scheduled_time}")

        # Validate required fields
        if not title or not class_id or not scheduled_date or not scheduled_time:
            response = jsonify({'success': False, 'message': 'Missing required fields'})
            response.headers['Content-Type'] = 'application/json'
            return response, 400

        if not pdf_file:
            response = jsonify({'success': False, 'message': 'PDF file is required'})
            response.headers['Content-Type'] = 'application/json'
            return response, 400

        if not allowed_file(pdf_file.filename):
            response = jsonify({'success': False, 'message': 'Only PDF files allowed'})
            response.headers['Content-Type'] = 'application/json'
            return response, 400

        # Create session directory
        session_id = _new_session_id()
        session_path = _session_dir(session_id)
        pdf_dir = session_path / 'pdf'
        pdf_dir.mkdir(parents=True, exist_ok=True)

        # Save PDF
        pdf_filename = secure_filename(pdf_file.filename or 'material.pdf')
        pdf_path = pdf_dir / pdf_filename
        pdf_file.save(str(pdf_path))
        logger.info(f"PDF saved: {pdf_path}")

        # Process PDF to get embeddings and curriculum
        pdf_hash = None
        try:
            pdf_hash = _process_pdf_for_session(session_id, pdf_path)
            logger.info(f"PDF processed, hash: {pdf_hash}")
        except Exception as e:
            logger.error(f"PDF processing error: {e}")
            # Continue even if processing fails - can retry later

        # Create session metadata
        metadata = {
            'session_id': session_id,
            'id': session_id,
            'title': title,
            'classId': class_id,
            'className': class_name or class_id,
            'teacherId': teacher_id,
            'teacherName': teacher_name,
            'scheduledDate': scheduled_date,
            'scheduledTime': scheduled_time,
            'durationMinutes': duration_minutes,
            'notes': notes,
            'pdfPath': str(pdf_path),
            'pdfHash': pdf_hash,
            'status': 'upcoming',
            'createdAt': datetime.now().isoformat(),
            'updatedAt': datetime.now().isoformat()
        }
        _write_json(_metadata_path(session_id), metadata)

        logger.info(f"✓ Session created: {session_id} - {title}")

        response = jsonify({'success': True, 'session': metadata})
        response.headers['Content-Type'] = 'application/json'
        return response

    except Exception as e:
        logger.error(f"Session creation error: {e}")
        import traceback
        traceback.print_exc()
        response = jsonify({'success': False, 'message': str(e)})
        response.headers['Content-Type'] = 'application/json'
        return response, 500


@app.route('/api/sessions/<session_id>', methods=['GET'])
def get_session(session_id):
    """Get single session details."""
    metadata_file = _metadata_path(session_id)
    if not metadata_file.exists():
        return jsonify({'success': False, 'message': 'Session not found'}), 404
    metadata = _read_json(metadata_file)
    return jsonify({'success': True, 'session': metadata})


@app.route('/api/sessions/<session_id>', methods=['DELETE'])
def delete_session(session_id):
    """Delete a session."""
    session_path = _session_dir(session_id)
    if not session_path.exists():
        return jsonify({'success': False, 'message': 'Session not found'}), 404

    import shutil
    shutil.rmtree(session_path)
    logger.info(f"Session deleted: {session_id}")
    return jsonify({'success': True})


@app.route('/api/sessions/<session_id>/status', methods=['PUT'])
def update_session_status(session_id):
    """Update session status.

    GUARD: Prevents transitioning completed/cancelled sessions to live/preparing.
    """
    data = request.get_json(silent=True) or {}
    new_status = data.get('status', '').strip()

    if new_status not in ['upcoming', 'preparing', 'live', 'completed', 'cancelled']:
        return jsonify({'success': False, 'message': 'Invalid status'}), 400

    metadata_file = _metadata_path(session_id)
    if not metadata_file.exists():
        return jsonify({'success': False, 'message': 'Session not found'}), 404

    metadata = _read_json(metadata_file)
    old_status = metadata.get('status')

    # GUARD: Never allow completed/cancelled sessions to become live/preparing
    if old_status in ['completed', 'cancelled'] and new_status in ['upcoming', 'preparing', 'live']:
        logger.warning(f"Blocked: Cannot transition {session_id} from {old_status} to {new_status}")
        return jsonify({
            'success': False,
            'message': f'Cannot change {old_status} session to {new_status}'
        }), 400

    metadata['status'] = new_status
    metadata['updatedAt'] = datetime.now().isoformat()

    if new_status == 'preparing' and old_status != 'preparing':
        metadata['preparing_at'] = datetime.now().isoformat()
    elif new_status == 'live' and old_status != 'live':
        metadata['started_at'] = datetime.now().isoformat()
    elif new_status == 'completed':
        metadata['completed_at'] = datetime.now().isoformat()
    elif new_status == 'cancelled':
        metadata['cancelled_at'] = datetime.now().isoformat()

    _write_json(metadata_file, metadata)
    logger.info(f"Session {session_id} status: {old_status} -> {new_status}")

    return jsonify({'success': True, 'session': metadata})


@app.route('/api/sessions/<session_id>/cancel', methods=['POST'])
def cancel_session(session_id):
    """Cancel an upcoming or preparing session."""
    try:
        metadata = _cancel_session(session_id)
        return jsonify({'success': True, 'session': metadata})
    except FileNotFoundError:
        return jsonify({'success': False, 'message': 'Session not found'}), 404
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)}), 400
    except Exception as e:
        logger.error(f"Cancel session error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/sessions/<session_id>/end', methods=['POST'])
def end_session(session_id):
    """End a live session immediately (mark as completed).

    This is the CORRECT way to end a session:
    - Sets status to 'completed'
    - Sets 'ended_manually' flag to prevent resurrection
    - Clears active session state
    """
    try:
        metadata = _end_session(session_id)
        return jsonify({'success': True, 'session': metadata})
    except FileNotFoundError:
        return jsonify({'success': False, 'message': 'Session not found'}), 404
    except Exception as e:
        logger.error(f"End session error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/sessions/clear-completed', methods=['POST', 'OPTIONS'])
def clear_completed_sessions():
    """Clear all completed sessions for a class."""
    # Handle CORS preflight
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers['Content-Type'] = 'application/json'
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        return response

    print(f"[CLEAR] Request received - Method: {request.method}, Path: {request.path}")

    try:
        # Parse request body
        data = request.get_json(silent=True)
        if data is None:
            print("[CLEAR] ✗ No JSON body provided or invalid JSON")
            response = jsonify({'success': False, 'message': 'Invalid JSON in request body'})
            response.headers['Content-Type'] = 'application/json'
            response.headers['Access-Control-Allow-Origin'] = '*'
            return response, 400

        class_id = data.get('classId', '').strip()
        role = data.get('role', 'unknown')

        print(f"[CLEAR] Clearing completed sessions for class: '{class_id}' (role: {role})")
        logger.info(f"Clearing completed sessions for class: {class_id} (role: {role})")

        if not class_id:
            print("[CLEAR] ✗ classId is missing or empty")
            response = jsonify({'success': False, 'message': 'classId is required'})
            response.headers['Content-Type'] = 'application/json'
            response.headers['Access-Control-Allow-Origin'] = '*'
            return response, 400

        import shutil
        deleted_count = 0
        deleted_sessions = []

        # Get all sessions
        all_sessions = _list_session_metadata()
        print(f"[CLEAR] Total sessions found: {len(all_sessions)}")

        # Filter and delete completed sessions for this class
        for metadata in all_sessions:
            session_status = metadata.get('status')
            session_class = metadata.get('classId', metadata.get('class', ''))
            session_id = metadata.get('session_id', metadata.get('id'))

            if session_status == 'completed':
                if _normalize_class_name(session_class).lower() == _normalize_class_name(class_id).lower():
                    session_path = _session_dir(session_id)
                    print(f"[CLEAR] Deleting session: {session_id} (class: {session_class})")
                    if session_path.exists():
                        try:
                            shutil.rmtree(session_path)
                            deleted_sessions.append(session_id)
                            deleted_count += 1
                            print(f"[CLEAR] ✓ Successfully deleted session: {session_id}")
                        except Exception as e:
                            print(f"[CLEAR] ✗ Failed to delete session {session_id}: {e}")
                            logger.error(f"Failed to delete session {session_id}: {e}")

        print(f"[CLEAR] ✓ Deleted {deleted_count} sessions: {deleted_sessions}")
        logger.info(f"Cleared {deleted_count} completed sessions for class {class_id}")

        # Build success response
        response = jsonify({
            'success': True,
            'deleted_count': deleted_count,
            'deleted_sessions': deleted_sessions
        })
        response.headers['Content-Type'] = 'application/json'
        response.headers['Access-Control-Allow-Origin'] = '*'
        return response

    except Exception as e:
        print(f"[CLEAR] ✗ Endpoint error: {e}")
        logger.error(f"Clear completed sessions endpoint error: {e}")
        import traceback
        traceback.print_exc()

        # Build error response
        response = jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        })
        response.headers['Content-Type'] = 'application/json'
        response.headers['Access-Control-Allow-Origin'] = '*'
        return response, 500


# ============================================================================
# PDF PROCESSING
# ============================================================================

def _process_pdf_for_session(session_id: str, pdf_path: Path) -> Optional[str]:
    """Process PDF and return hash."""
    try:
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

        # Read PDF bytes
        with open(pdf_path, 'rb') as f:
            pdf_bytes = f.read()

        # Compute fingerprint
        pdf_hash = compute_bytes_hash(pdf_bytes)
        chroma_path = get_chroma_path_for_pdf(pdf_hash, base_dir=str(SENKU_ROOT / 'data' / 'chroma_db'))

        # Check if already processed
        if pdf_embeddings_exist(pdf_hash, base_dir=str(SENKU_ROOT / 'data' / 'chroma_db')):
            logger.info(f"PDF already processed, reusing embeddings: {pdf_hash}")
            # Load text for curriculum if needed
            loader = DocumentLoader()
            full_text = loader.load_pdf(str(pdf_path))
            curriculum = load_curriculum(pdf_hash)
            if not curriculum:
                extractor = CurriculumExtractor()
                curriculum = extractor.extract_curriculum(full_text, None)
                try:
                    from ingestion.curriculum_enhancer import CurriculumEnhancer
                    enhancer = CurriculumEnhancer()
                    curriculum = enhancer.enhance(curriculum, full_text, pdf_hash)
                except Exception:
                    pass
                save_curriculum(pdf_hash, curriculum)
            return pdf_hash

        # Extract text
        loader = DocumentLoader()
        full_text = loader.load_pdf(str(pdf_path))

        # Chunk text
        chunks = chunk_text(full_text, chunk_size=600, chunk_overlap=60)

        # Generate embeddings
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
            raise Exception("Failed to generate embeddings")

        # Store in vector database
        db = VectorDatabase(
            collection_name='ai_tutor_documents',
            persist_directory=str(chroma_path)
        )
        db.add_documents(valid_chunks, valid_embeddings)

        # Extract curriculum
        extractor = CurriculumExtractor()
        curriculum = extractor.extract_curriculum(full_text, chunks)

        # Enhance curriculum
        try:
            from ingestion.curriculum_enhancer import CurriculumEnhancer
            enhancer = CurriculumEnhancer()
            curriculum = enhancer.enhance(curriculum, full_text, pdf_hash)
        except Exception as e:
            logger.warning(f"Curriculum enhancement skipped: {e}")

        save_curriculum(pdf_hash, curriculum)
        return pdf_hash

    except Exception as e:
        logger.error(f"PDF processing failed: {e}")
        raise


@app.route('/api/process', methods=['POST'])
def process_textbook():
    """Process uploaded PDF textbook (streaming)."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only PDF allowed'}), 400

    try:
        pdf_bytes = file.read()

        def generate():
            try:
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

                yield f'data: {json.dumps({"step": "fingerprint", "progress": 10, "message": "Computing PDF fingerprint..."})}\n\n'
                pdf_hash = compute_bytes_hash(pdf_bytes)

                yield f'data: {json.dumps({"step": "check", "progress": 20, "message": "Checking for existing embeddings..."})}\n\n'
                chroma_path = get_chroma_path_for_pdf(pdf_hash, base_dir=str(SENKU_ROOT / 'data' / 'chroma_db'))

                if pdf_embeddings_exist(pdf_hash, base_dir=str(SENKU_ROOT / 'data' / 'chroma_db')):
                    yield f'data: {json.dumps({"step": "check", "progress": 40, "message": "Found existing embeddings! Reusing..."})}\n\n'
                    db = VectorDatabase(
                        collection_name='ai_tutor_documents',
                        persist_directory=str(chroma_path)
                    )
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                        tmp_file.write(pdf_bytes)
                        tmp_path = tmp_file.name
                    yield f'data: {json.dumps({"step": "extract", "progress": 50, "message": "Extracting text for curriculum..."})}\n\n'
                    loader = DocumentLoader()
                    full_text = loader.load_pdf(tmp_path)
                    os.unlink(tmp_path)
                    chunks = None
                else:
                    yield f'data: {json.dumps({"step": "extract", "progress": 30, "message": "Extracting text from PDF..."})}\n\n'
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                        tmp_file.write(pdf_bytes)
                        tmp_path = tmp_file.name
                    loader = DocumentLoader()
                    full_text = loader.load_pdf(tmp_path)

                    yield f'data: {json.dumps({"step": "chunk", "progress": 40, "message": "Chunking text..."})}\n\n'
                    chunks = chunk_text(full_text, chunk_size=600, chunk_overlap=60)

                    yield f'data: {json.dumps({"step": "embed", "progress": 50, "message": "Generating embeddings..."})}\n\n'
                    generator = EmbeddingGenerator(provider='gemini')
                    embeddings = generator.generate_embeddings_batch(chunks)

                    valid_chunks = []
                    valid_embeddings = []
                    for i, emb in enumerate(embeddings):
                        if emb and len(emb) > 0:
                            valid_chunks.append(chunks[i])
                            valid_embeddings.append(emb)

                    if not valid_chunks:
                        yield f'data: {json.dumps({"error": "Failed to generate embeddings"})}\n\n'
                        return

                    yield f'data: {json.dumps({"step": "store", "progress": 70, "message": "Storing in vector database..."})}\n\n'
                    db = VectorDatabase(
                        collection_name='ai_tutor_documents',
                        persist_directory=str(chroma_path)
                    )
                    db.add_documents(valid_chunks, valid_embeddings)
                    os.unlink(tmp_path)

                yield f'data: {json.dumps({"step": "curriculum", "progress": 80, "message": "Extracting curriculum..."})}\n\n'
                extractor = CurriculumExtractor()
                curriculum = extractor.extract_curriculum(full_text, chunks)

                yield f'data: {json.dumps({"step": "enhance", "progress": 90, "message": "Validating curriculum quality..."})}\n\n'
                try:
                    from ingestion.curriculum_enhancer import CurriculumEnhancer
                    enhancer = CurriculumEnhancer()
                    curriculum = enhancer.enhance(curriculum, full_text, pdf_hash)
                except Exception:
                    pass

                save_curriculum(pdf_hash, curriculum)

                curriculum_data = [
                    {'title': unit['title'], 'type': unit['type']}
                    for unit in curriculum
                ]

                yield f'data: {json.dumps({"step": "complete", "progress": 100, "message": "Processing complete!", "curriculum": curriculum_data, "pdf_hash": pdf_hash})}\n\n'

            except Exception as e:
                yield f'data: {json.dumps({"error": str(e)})}\n\n'

        return app.response_class(generate(), mimetype='text/event-stream')

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================================================
# TEACHING ENGINE
# ============================================================================

@app.route('/api/teach', methods=['POST'])
def start_teaching():
    """Start autonomous teaching session."""
    try:
        data = request.json
        pdf_hash = data.get('pdf_hash')
        session_id = data.get('session_id')
        voice_enabled = data.get('voice_enabled', True)

        if not pdf_hash:
            return jsonify({'error': 'PDF hash required'}), 400

        # Stop any existing teaching session
        if app_state.get('teaching_active', False):
            logger.info("Stopping existing teaching session before starting new one...")
            app_state['teaching_stopped'] = True
            app_state['teaching_paused'] = False
            time.sleep(0.5)

        # Import teaching components
        from vector_store.database import VectorDatabase
        from vector_store.embeddings import EmbeddingGenerator
        from ingestion.pdf_fingerprint import get_chroma_path_for_pdf
        from teaching.autonomous_teacher import AutonomousTeacher

        # Get ChromaDB path
        chroma_path = get_chroma_path_for_pdf(pdf_hash, base_dir=str(SENKU_ROOT / 'data' / 'chroma_db'))

        if not os.path.exists(chroma_path):
            return jsonify({'error': 'PDF not processed'}), 400

        # Initialize components
        db = VectorDatabase(
            collection_name='ai_tutor_documents',
            persist_directory=str(chroma_path)
        )
        embedder = EmbeddingGenerator(provider='gemini')

        # Load curriculum
        curriculum = load_curriculum(pdf_hash)
        if not curriculum:
            return jsonify({'error': 'Curriculum not found. Please reprocess the PDF.'}), 400

        logger.info(f"Starting teaching session for PDF: {pdf_hash}")
        logger.info(f"Curriculum has {len(curriculum)} units")

        # Clean up old audio files
        audio_dir = SENKU_ROOT / 'web' / 'audio'
        if audio_dir.is_dir():
            for f in audio_dir.iterdir():
                if f.name.startswith('sentence_') and f.suffix == '.wav':
                    try:
                        f.unlink()
                    except Exception:
                        pass

        # Create autonomous teacher
        teacher = AutonomousTeacher(
            vector_database=db,
            embedding_generator=embedder,
            curriculum=curriculum,
            pdf_hash=pdf_hash,
            ollama_model='mistral'
        )

        # Enable voice
        if voice_enabled:
            try:
                teacher.enable_voice(rate=130, volume=1.0, voice_gender='male')
            except Exception as e:
                logger.warning(f"Could not enable voice: {e}")

        # Update state
        app_state['current_teacher'] = teacher
        app_state['teaching_active'] = True
        app_state['teaching_stopped'] = False
        app_state['teaching_paused'] = False
        app_state['active_session_id'] = session_id

        def generate():
            try:
                for progress in teacher.teach_entire_curriculum_with_highlighting():
                    if app_state.get('teaching_stopped', False):
                        logger.info("Teaching stopped by user")
                        yield f'data: {json.dumps({"type": "stopped", "message": "Teaching stopped by user"})}\n\n'
                        break

                    while app_state.get('teaching_paused', False):
                        time.sleep(0.5)
                        if app_state.get('teaching_stopped', False):
                            logger.info("Teaching stopped while paused")
                            yield f'data: {json.dumps({"type": "stopped", "message": "Teaching stopped"})}\n\n'
                            break

                    if app_state.get('teaching_stopped', False):
                        break

                    yield f'data: {json.dumps(progress)}\n\n'

                # Teaching completed - mark session as completed
                if session_id and not app_state.get('teaching_stopped', False):
                    try:
                        _complete_session(session_id)
                    except Exception:
                        pass

                app_state['teaching_active'] = False
                app_state['current_teacher'] = None
                app_state['teaching_stopped'] = False
                app_state['teaching_paused'] = False
                app_state['active_session_id'] = None

            except Exception as e:
                logger.error(f"Teaching error: {e}")
                yield f'data: {json.dumps({"error": str(e)})}\n\n'
                app_state['teaching_active'] = False
                app_state['current_teacher'] = None
                app_state['teaching_stopped'] = False
                app_state['teaching_paused'] = False
                app_state['active_session_id'] = None

        return app.response_class(generate(), mimetype='text/event-stream')

    except Exception as e:
        logger.error(f"Teaching start error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/teach/stop', methods=['POST'])
def stop_teaching():
    """Stop the current teaching session."""
    try:
        app_state['teaching_stopped'] = True
        app_state['teaching_paused'] = False

        if app_state.get('current_teacher'):
            app_state['current_teacher'].stop_teaching()
            logger.info("Teaching session stopped (Piper process terminated)")

        # Mark session as completed
        session_id = app_state.get('active_session_id')
        if session_id:
            try:
                _complete_session(session_id)
            except Exception:
                pass

        return jsonify({'status': 'stopped'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/teach/pause', methods=['POST'])
def pause_teaching():
    """Pause or resume the current teaching session."""
    try:
        current_state = app_state.get('teaching_paused', False)
        new_state = not current_state

        teacher = app_state.get('current_teacher')

        if new_state:  # Pausing
            app_state['teaching_paused'] = True
            if teacher:
                teacher.interrupt()
                logger.info("Soft pause triggered")
            status = 'paused'
        else:  # Resuming
            app_state['teaching_paused'] = False
            if teacher:
                from teaching.autonomous_teacher import TeachingState
                teacher.teaching_state = TeachingState.TEACHING
                if teacher.wake_word_listener:
                    teacher.wake_word_listener.reset_debounce()
                logger.info("Resume triggered")
            status = 'resumed'

        return jsonify({'status': status, 'paused': app_state['teaching_paused']})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================================================
# SESSION SCHEDULER
# ============================================================================

def _scheduler_loop():
    """Background scheduler to update session statuses.

    State transitions:
    - UPCOMING → PREPARING (2 minutes before scheduled time)
    - PREPARING → LIVE (at scheduled time)
    - LIVE → COMPLETED (after duration, only if teaching not active)

    CRITICAL GUARDS:
    - NEVER transition completed sessions (they are final)
    - NEVER transition cancelled sessions (they are final)
    - Sessions with 'ended_manually' flag are NEVER resurrected
    """
    from datetime import timedelta

    while True:
        try:
            now = datetime.now()
            for metadata in _list_session_metadata():
                session_id = metadata.get('session_id', metadata.get('id'))
                status = metadata.get('status')

                # Skip if no session_id
                if not session_id:
                    continue

                # CRITICAL: Skip terminal states - these are FINAL
                if status in ['cancelled', 'completed']:
                    continue

                # CRITICAL: Skip manually ended sessions
                if metadata.get('ended_manually'):
                    continue

                scheduled_date = metadata.get('scheduledDate')
                scheduled_time = metadata.get('scheduledTime')

                # Handle UPCOMING → PREPARING (2 min before)
                if status == 'upcoming':
                    if scheduled_date and scheduled_time:
                        try:
                            scheduled_dt = _parse_datetime(scheduled_date, scheduled_time)
                            preparing_dt = scheduled_dt - timedelta(minutes=PREPARING_BEFORE_MINUTES)

                            if now >= preparing_dt:
                                _prepare_session(session_id)
                                logger.info(f"Scheduler: Session {session_id} is now PREPARING")
                        except Exception as e:
                            logger.error(f"Scheduler error (upcoming) for {session_id}: {e}")

                # Handle PREPARING → LIVE (at scheduled time)
                elif status == 'preparing':
                    if scheduled_date and scheduled_time:
                        try:
                            scheduled_dt = _parse_datetime(scheduled_date, scheduled_time)
                            if now >= scheduled_dt:
                                _start_session_live(session_id)
                                logger.info(f"Scheduler: Session {session_id} is now LIVE")
                        except Exception as e:
                            logger.error(f"Scheduler error (preparing) for {session_id}: {e}")

                # Handle LIVE → COMPLETED (based on duration)
                elif status == 'live':
                    started_at = metadata.get('started_at')
                    duration_minutes = metadata.get('durationMinutes', 45)

                    if started_at:
                        try:
                            started_dt = datetime.fromisoformat(started_at)
                            end_dt = started_dt + timedelta(minutes=duration_minutes)

                            if now >= end_dt:
                                # Don't auto-complete if teaching is still active
                                if app_state.get('active_session_id') != session_id:
                                    _complete_session(session_id)
                                    logger.info(f"Scheduler: Session {session_id} auto-completed (duration exceeded)")
                        except Exception as e:
                            logger.error(f"Scheduler error (live) for {session_id}: {e}")

        except Exception as e:
            logger.error(f"Scheduler loop error: {e}")

        time.sleep(SCHEDULER_INTERVAL_SECONDS)


def start_scheduler():
    """Start the background scheduler thread."""
    worker = threading.Thread(target=_scheduler_loop, daemon=True, name='senku-session-scheduler')
    worker.start()
    logger.info("Session scheduler started")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("  SENKU UNIFIED SERVER (server.py)")
    print("  This is the CORRECT server for session management!")
    print("=" * 60)
    print("\nAvailable API Routes:")
    print("  GET/POST /api/sessions        - List/Create sessions")
    print("  GET      /api/sessions/<id>   - Get session details")
    print("  DELETE   /api/sessions/<id>   - Delete session")
    print("  PUT      /api/sessions/<id>/status - Update status")
    print("  POST     /api/teach           - Start teaching (SSE)")
    print("  GET      /api/status          - Server status")
    print("\nFrontend: http://localhost:5000")
    print("API Base:  http://localhost:5000/api")
    print("\nPress Ctrl+C to stop\n")

    # Boot all models at startup
    print("\n[*] Loading AI models (this may take 1-2 minutes)...\n")
    try:
        from core.model_boot_manager import boot_all_models
        manager = boot_all_models()
        app_state['models_ready'] = manager.is_ready
        if manager.is_ready:
            print("\n[OK] ALL MODELS LOADED AND READY")
        else:
            print("\n[WARN] Some models failed to load - teaching may be affected")
    except Exception as e:
        logger.warning(f"Model boot skipped: {e}")
        print(f"\n[WARN] Model boot skipped: {e}")
        app_state['models_ready'] = False

    # Start scheduler
    start_scheduler()
    print("[OK] Session scheduler started (checking every 10 seconds)")
    print("\n" + "=" * 60)
    print("SENKU IS READY FOR TEACHING")
    print("=" * 60 + "\n")

    # Run Flask (disable reloader to prevent interruptions)
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True, use_reloader=False)

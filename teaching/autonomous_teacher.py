"""
Autonomous Teaching Engine

A FULLY AUTONOMOUS AI TEACHER that teaches entire textbooks end-to-end.

Features:
- Teaches chapter-by-chapter automatically
- NO user input required for topics
- Speaks like a real classroom teacher
- Human-like, conversational explanations
- Works completely offline with Ollama
- Uses textbook content ONLY

This is NOT a chatbot. This is an autonomous AI teacher.
"""

import logging
import time
from pathlib import Path
from typing import List, Dict, Optional, Generator

from teaching.rag_engine import generate_with_ollama

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AutonomousTeacher:
    """
    Autonomous AI Teacher that teaches entire textbooks automatically.
    
    Behavior:
    - Analyzes curriculum
    - Teaches each chapter sequentially
    - Speaks like a real human teacher
    - No user input required
    - Works offline with Ollama
    """
    
    def __init__(
        self,
        vector_database,
        embedding_generator,
        curriculum: List[Dict[str, str]],
        pdf_hash: str,
        ollama_model: str = "mistral",
        output_dir: str = "./lectures/autonomous"
    ):
        """
        Initialize the Autonomous Teacher.
        
        Args:
            vector_database: VectorDatabase instance
            embedding_generator: EmbeddingGenerator instance
            curriculum: List of teaching units (chapters/sections)
            pdf_hash: SHA-256 hash of the PDF (for cache keying)
            ollama_model: Ollama model to use (default: mistral)
            output_dir: Directory to save lectures
        """
        self.vector_db = vector_database
        self.embedding_gen = embedding_generator
        self.curriculum = curriculum
        self.pdf_hash = pdf_hash
        self.ollama_model = ollama_model
        self.output_dir = Path(output_dir)
        
        # Create lecture cache directory
        self.cache_dir = Path("./data/lectures") / pdf_hash
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Create output directory (for backward compatibility)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Teaching state
        self.current_unit = 0
        self.teaching_complete = False
        
        # TTS Engine (optional)
        self.tts_engine = None
        self.voice_enabled = False
        
        logger.info(
            f"AutonomousTeacher initialized: {len(curriculum)} units, "
            f"model={ollama_model}, cache_dir={self.cache_dir}"
        )
    
    def enable_voice(self, rate: int = 150, volume: float = 0.9, voice_gender: str = "female"):
        """
        Enable text-to-speech voice output.
        
        Args:
            rate: Speech rate in words per minute (default: 150 for clarity)
            volume: Volume level 0.0-1.0 (default: 0.9)
            voice_gender: Preferred voice gender "female" or "male"
        """
        try:
            from teaching.tts_engine import create_tts_engine
            
            self.tts_engine = create_tts_engine(
                rate=rate,
                volume=volume,
                voice_gender=voice_gender
            )
            self.voice_enabled = True
            
            logger.info("🔊 Voice output enabled")
            
        except Exception as e:
            logger.error(f"Failed to enable voice: {e}")
            logger.warning("Teaching will continue without voice output")
            self.voice_enabled = False
    
    def disable_voice(self):
        """Disable text-to-speech voice output."""
        if self.tts_engine:
            self.tts_engine.cleanup()
            self.tts_engine = None
        
        self.voice_enabled = False
        logger.info("🔇 Voice output disabled")
    
    def teach_entire_curriculum(self) -> Generator[Dict[str, str], None, None]:
        """
        Teach the entire curriculum automatically.
        
        Yields:
            Dictionary with teaching progress:
            {
                'unit_number': int,
                'unit_title': str,
                'lecture': str,
                'progress': str (e.g., "3/10"),
                'is_complete': bool
            }
        """
        logger.info("==" * 60)
        logger.info("AUTONOMOUS TEACHING SESSION STARTED")
        if self.voice_enabled:
            logger.info("🔊 Voice output: ENABLED")
        logger.info("=" * 60)
        
        total_units = len(self.curriculum)
        
        for i, unit in enumerate(self.curriculum, 1):
            logger.info(f"\n📚 Teaching Unit {i}/{total_units}: {unit['title']}")
            
            # Generate lecture for this unit
            lecture = self._teach_unit(unit, i, total_units)
            
            # Save lecture
            self._save_lecture(unit, lecture, i)
            
            # Speak the lesson if voice is enabled
            if self.voice_enabled and self.tts_engine:
                try:
                    logger.info(f"  🔊 Speaking lesson {i}...")
                    self.tts_engine.speak_lesson(lecture, i)
                except Exception as e:
                    logger.error(f"  ✗ Voice output failed: {e}")
                    logger.info("  Continuing without voice...")
            
            # Yield progress
            yield {
                'unit_number': i,
                'unit_title': unit['title'],
                'lecture': lecture,
                'progress': f"{i}/{total_units}",
                'is_complete': i == total_units
            }
            
            # Small delay between units (optional, for pacing)
            if i < total_units:

                time.sleep(1)
        
        self.teaching_complete = True
        logger.info("\n" + "=" * 60)
        logger.info("✅ AUTONOMOUS TEACHING SESSION COMPLETE")
        logger.info("=" * 60)
    
    def teach_entire_curriculum_with_highlighting(self) -> Generator[Dict[str, any], None, None]:
        """
        Teach the entire curriculum with sentence-level highlighting support.
        
        This method yields progress updates for each sentence, enabling
        synchronized bold highlighting in the UI.
        
        Yields:
            Dictionary with teaching progress:
            {
                'type': 'lesson_start' | 'sentence_start' | 'sentence_end' | 'lesson_end',
                'unit_number': int,
                'unit_title': str,
                'lecture': str (full lecture text),
                'sentences': List[str] (all sentences),
                'sentence_index': int (current sentence index),
                'sentence_text': str (current sentence),
                'progress': str (e.g., "3/10"),
                'is_complete': bool
            }
        """
        logger.info("=" * 60)
        logger.info("AUTONOMOUS TEACHING SESSION STARTED (WITH HIGHLIGHTING)")
        if self.voice_enabled:
            logger.info("🔊 Voice output: ENABLED")
        logger.info("=" * 60)
        
        total_units = len(self.curriculum)
        
        for i, unit in enumerate(self.curriculum, 1):
            logger.info(f"\n📚 Teaching Unit {i}/{total_units}: {unit['title']}")
            
            # Generate lecture for this unit
            lecture = self._teach_unit(unit, i, total_units)
            
            # Save lecture
            self._save_lecture(unit, lecture, i)
            
            # Get sentences for highlighting
            sentences = []
            if self.tts_engine:
                sentences = self.tts_engine.get_sentences(lecture)
            
            # Yield lesson start
            yield {
                'type': 'lesson_start',
                'unit_number': i,
                'unit_title': unit['title'],
                'lecture': lecture,
                'sentences': sentences,
                'progress': f"{i}/{total_units}",
                'is_complete': False
            }
            
            # Speak the lesson with sentence-by-sentence callbacks
            if self.voice_enabled and self.tts_engine:
                try:
                    logger.info(f"  🔊 Speaking lesson {i} with highlighting...")
                    
                    # Define callbacks for sentence highlighting
                    def on_sentence_start(sentence_index, sentence_text):
                        # This will be called in the TTS thread, but we can't yield here
                        # Instead, we'll handle highlighting differently
                        pass
                    
                    def on_sentence_end(sentence_index, sentence_text):
                        pass
                    
                    # For now, we'll use the simpler approach of yielding before speaking
                    # The UI will handle highlighting based on timing
                    import time
                    
                    # Introduce the lesson
                    time.sleep(1.0)
                    
                    # Speak each sentence and yield progress
                    for idx, sentence in enumerate(sentences):
                        if sentence.strip():
                            # Yield sentence start (for bold highlighting)
                            yield {
                                'type': 'sentence_start',
                                'unit_number': i,
                                'unit_title': unit['title'],
                                'lecture': lecture,
                                'sentences': sentences,
                                'sentence_index': idx,
                                'sentence_text': sentence,
                                'progress': f"{i}/{total_units}",
                                'is_complete': False
                            }
                            
                            # Small pause before speaking
                            time.sleep(0.3)
                            
                            # Speak the sentence
                            self.tts_engine.engine.say(sentence)
                            self.tts_engine.engine.runAndWait()
                            
                            # Yield sentence end (to remove bold)
                            yield {
                                'type': 'sentence_end',
                                'unit_number': i,
                                'unit_title': unit['title'],
                                'lecture': lecture,
                                'sentences': sentences,
                                'sentence_index': idx,
                                'sentence_text': sentence,
                                'progress': f"{i}/{total_units}",
                                'is_complete': False
                            }
                            
                            # Small pause between sentences
                            time.sleep(0.2)
                    
                except Exception as e:
                    logger.error(f"  ✗ Voice output failed: {e}")
                    logger.info("  Continuing without voice...")
            
            # Yield lesson end
            yield {
                'type': 'lesson_end',
                'unit_number': i,
                'unit_title': unit['title'],
                'lecture': lecture,
                'sentences': sentences,
                'progress': f"{i}/{total_units}",
                'is_complete': i == total_units
            }
            
            # Small delay between units
            if i < total_units:
                time.sleep(1)
        
        self.teaching_complete = True
        logger.info("\n" + "=" * 60)
        logger.info("✅ AUTONOMOUS TEACHING SESSION COMPLETE")
        logger.info("=" * 60)
    
    def _teach_unit(self, unit: Dict[str, str], unit_num: int, total_units: int) -> str:
        """
        Teach a single curriculum unit.
        
        IMPLEMENTS LECTURE CACHING:
        - Checks cache before generating
        - Loads cached lecture if available
        - Generates and caches new lectures
        
        Args:
            unit: Curriculum unit dict
            unit_num: Current unit number
            total_units: Total number of units
        
        Returns:
            Generated or cached lecture text
        """
        unit_title = unit['title']
        
        # Check cache first
        cache_file = self.cache_dir / f"lesson_{unit_num}.txt"
        
        if cache_file.exists():
            logger.info(f"  📦 Loading cached lecture: {cache_file.name}")
            try:
                cached_lecture = cache_file.read_text(encoding='utf-8')
                logger.info(f"  ✓ Cached lecture loaded ({len(cached_lecture)} chars)")
                return cached_lecture
            except Exception as e:
                logger.warning(f"  ⚠️ Failed to load cache: {e}. Regenerating...")
        
        # Cache miss - generate new lecture
        try:
            # Step 1: Retrieve relevant content
            logger.info(f"  📖 Retrieving content for: {unit_title}")
            context = self._retrieve_context(unit_title)
            
            if not context:
                logger.warning(f"  ⚠️ No content found for: {unit_title}")
                lecture = self._generate_no_content_message(unit_title, unit_num, total_units)
            else:
                # Step 2: Generate human-like lecture
                logger.info(f"  🎓 Generating lecture...")
                lecture = self._generate_teacher_lecture(unit_title, context, unit_num, total_units)
                logger.info(f"  ✓ Lecture generated ({len(lecture)} chars)")
            
            # Step 3: Save to cache
            try:
                cache_file.write_text(lecture, encoding='utf-8')
                logger.info(f"  💾 Cached lecture: {cache_file.name}")
            except Exception as e:
                logger.warning(f"  ⚠️ Failed to cache lecture: {e}")
            
            return lecture
            
        except Exception as e:
            logger.error(f"  ✗ Error teaching unit: {e}")
            return f"Error teaching {unit_title}: {str(e)}"

    
    def _retrieve_context(self, topic: str, top_k: int = 3) -> str:
        """
        Retrieve relevant textbook content for a topic.
        
        OPTIMIZED FOR OLLAMA:
        - Reduced top_k to 3 (from 8) to limit context size
        - Truncates each chunk to ~450 characters
        - Prevents timeout issues with large content
        
        Args:
            topic: Topic to retrieve content for
            top_k: Number of chunks to retrieve (default: 3, reduced from 8)
        
        Returns:
            Combined context text (truncated for optimal Ollama performance)
        """
        try:
            # Generate query embedding
            query_embedding = self.embedding_gen.generate_embedding(topic)
            
            if not query_embedding:
                return ""
            
            # Search vector database (reduced top_k for smaller context)
            results = self.vector_db.similarity_search(query_embedding, top_k=top_k)
            
            if not results:
                return ""
            
            # Combine chunks with truncation to prevent timeout
            chunks = []
            for text, _, _ in results:
                # Truncate each chunk to ~450 characters to keep context manageable
                truncated = text[:450] if len(text) > 450 else text
                chunks.append(truncated)
            
            combined_context = "\n\n---\n\n".join(chunks)
            
            logger.info(f"  Retrieved {len(chunks)} chunks, total context: {len(combined_context)} chars")
            
            return combined_context
            
        except Exception as e:
            logger.error(f"Retrieval failed: {e}")
            return ""
    
    def _generate_teacher_lecture(
        self,
        topic: str,
        context: str,
        unit_num: int,
        total_units: int
    ) -> str:
        """
        Generate a human-like teacher lecture using Ollama.
        
        This is the CORE of autonomous teaching.
        The prompt ensures natural, conversational, teacher-like speech.
        
        CLEAN OUTPUT FORMAT:
        - Lesson numbering controlled by code, NOT LLM
        - LLM outputs ONLY teaching content
        - No verbose separators
        
        INCLUDES GRACEFUL ERROR HANDLING:
        - If Ollama times out, returns a friendly teacher message
        - Teaching continues with next topic instead of crashing
        
        Args:
            topic: Topic/chapter title
            context: Retrieved textbook content
            unit_num: Current unit number
            total_units: Total units in curriculum
        
        Returns:
            Generated lecture text (or friendly error message if timeout)
        """
        # Simplified prompt - LLM outputs ONLY teaching content
        prompt = f"""You are a classroom teacher. Teach this topic briefly and clearly.

TOPIC: {topic}

TEXTBOOK CONTENT:
{context}

INSTRUCTIONS:
1. Speak like a real teacher (use "we", "let's", "today")
2. Be warm and encouraging
3. Explain step-by-step clearly
4. Use ONLY the textbook content above
5. Keep it conversational, not bullet points
6. Aim for 200-300 words (brief but complete)
7. DO NOT include any headers, lesson numbers, or separators
8. Output ONLY the teaching content

STRUCTURE:
1. Brief introduction (1-2 sentences)
2. Main explanation (2-3 paragraphs)
3. Quick recap (1-2 sentences)

Now, teach this lesson:"""

        try:
            # Generate with Ollama
            lecture_content = generate_with_ollama(prompt, model=self.ollama_model)
            
            # Add clean header (controlled by code, not LLM)
            header = f"Lesson {unit_num}\n\n"
            
            return header + lecture_content.strip()
            
        except Exception as e:
            # Graceful error handling - return friendly teacher message
            logger.warning(f"Ollama generation failed for '{topic}': {e}")
            logger.info("  Generating friendly error message and continuing...")
            
            return self._generate_timeout_message(topic, unit_num, total_units)

    
    def _generate_timeout_message(self, topic: str, unit_num: int, total_units: int) -> str:
        """
        Generate a friendly teacher-style message when Ollama times out.
        
        This allows teaching to continue gracefully instead of crashing.
        """
        return f"""Lesson {unit_num}

Hello students! I apologize, but I'm having some difficulty preparing 
this particular lesson on "{topic}" right now. The content might be 
quite detailed, and I need a bit more time to organize it properly.

Rather than keep you waiting, let's move forward to the next topic, 
and we can come back to this one later if needed.

Don't worry - this sometimes happens when we're dealing with very 
complex or lengthy material. The important thing is that we keep 
learning and making progress together!

Let's continue with our next lesson.

---
Note: This topic may require breaking down into smaller sub-topics 
for better teaching. You can try requesting this topic specifically 
in the topic-based tutor mode (python app.py) for a more focused 
explanation."""

    
    def _generate_no_content_message(self, topic: str, unit_num: int, total_units: int) -> str:
        """Generate a message when no content is found for a topic."""
        return f"""Lesson {unit_num}

I apologize, but I could not find sufficient content in the textbook 
about "{topic}" to teach this lesson properly.

This might mean:
- The topic is not covered in detail in this textbook
- The topic might be referenced elsewhere with different terminology

Let's move on to the next lesson."""

    
    def _save_lecture(self, unit: Dict[str, str], lecture: str, unit_num: int):
        """
        Save lecture to file.
        
        Args:
            unit: Curriculum unit
            lecture: Generated lecture text
            unit_num: Unit number
        """
        try:
            # Create safe filename
            safe_title = "".join(c if c.isalnum() else "_" for c in unit['title'])
            filename = f"{unit_num:02d}_{safe_title}.txt"
            filepath = self.output_dir / filename
            
            # Save lecture
            filepath.write_text(lecture, encoding='utf-8')
            
            logger.info(f"  💾 Saved: {filepath.name}")
            
        except Exception as e:
            logger.error(f"Failed to save lecture: {e}")
    
    def get_teaching_progress(self) -> Dict[str, any]:
        """
        Get current teaching progress.
        
        Returns:
            Dictionary with progress information
        """
        return {
            'total_units': len(self.curriculum),
            'current_unit': self.current_unit,
            'is_complete': self.teaching_complete,
            'progress_percent': (self.current_unit / len(self.curriculum) * 100) 
                               if self.curriculum else 0
        }


def create_autonomous_teacher(
    vector_database,
    embedding_generator,
    curriculum: List[Dict[str, str]],
    pdf_hash: str,
    ollama_model: str = "mistral"
) -> AutonomousTeacher:
    """
    Factory function to create an AutonomousTeacher.
    
    Args:
        vector_database: VectorDatabase instance
        embedding_generator: EmbeddingGenerator instance
        curriculum: List of teaching units
        pdf_hash: SHA-256 hash of the PDF (for cache keying)
        ollama_model: Ollama model name
    
    Returns:
        AutonomousTeacher instance
    """
    return AutonomousTeacher(
        vector_database=vector_database,
        embedding_generator=embedding_generator,
        curriculum=curriculum,
        pdf_hash=pdf_hash,
        ollama_model=ollama_model
    )

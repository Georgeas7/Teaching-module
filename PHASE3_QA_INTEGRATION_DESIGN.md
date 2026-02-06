# Phase 3: Student Question-Answering Integration Design

## 🎯 Design Objective

Integrate student question-answering during autonomous teaching sessions **without breaking**:
- ✅ Interruption responsiveness (1-2 second response time)
- ✅ Persistent TTS process (Piper stays alive)
- ✅ Background lesson generation (next lesson generates while teaching)
- ✅ Existing state machine (TEACHING/INTERRUPTED)
- ✅ Chunk-based audio playback (4-6 word chunks)

---

## 🏗️ Architecture Overview

### Current State Machine
```
TEACHING ←→ INTERRUPTED
```

### Proposed State Machine (Minimal Extension)
```
TEACHING ←→ INTERRUPTED ←→ ANSWERING_QUESTION
```

**Key Principle**: Q&A is a **special case of interruption**, not a separate flow.

---

## 📋 Design Principles

1. **Minimal State Addition**: Add only ONE new state: `ANSWERING_QUESTION`
2. **Reuse Existing Infrastructure**: Use existing RAG, TTS, and chunking systems
3. **No Breaking Changes**: All existing methods continue to work unchanged
4. **Clean Integration**: Q&A fits naturally into interruption flow
5. **Preserve Performance**: No impact on teaching speed or responsiveness

---

## 🔧 Implementation Strategy

### 1. State Machine Extension

**File**: `teaching/autonomous_teacher.py`

**Change**: Extend `TeachingState` enum

```python
class TeachingState(Enum):
    """
    Teaching state for interruption control.
    
    TEACHING: Teacher is actively teaching
    INTERRUPTED: Teacher has been interrupted and is paused
    ANSWERING_QUESTION: Teacher is answering a student question
    """
    TEACHING = "teaching"
    INTERRUPTED = "interrupted"
    ANSWERING_QUESTION = "answering_question"  # NEW
```

**Impact**: Zero breaking changes - existing code only checks for TEACHING/INTERRUPTED

---

### 2. Question-Answering Method

**File**: `teaching/autonomous_teacher.py`

**New Method**: `answer_question(question: str) -> str`

```python
def answer_question(self, question: str) -> str:
    """
    Answer a student question using RAG without breaking teaching flow.
    
    INTEGRATION STRATEGY:
    - Uses existing RAG retrieval (_retrieve_context)
    - Uses existing Ollama generation (generate_with_ollama)
    - Uses existing TTS chunking (chunk_sentence)
    - Uses existing persistent Piper process
    - Transitions: INTERRUPTED → ANSWERING_QUESTION → INTERRUPTED
    
    Args:
        question: Student's question text
    
    Returns:
        Generated answer text
    
    Yields:
        Progress events for frontend synchronization:
        - 'question_received'
        - 'generating_answer'
        - 'answer_ready'
        - 'answer_sentence_start'
        - 'answer_sentence_end'
        - 'answer_complete'
    """
    # Validation
    if self.teaching_state == TeachingState.TEACHING:
        logger.warning("Cannot answer question while teaching - interrupt first")
        return None
    
    if self.teaching_state != TeachingState.INTERRUPTED:
        logger.warning(f"Cannot answer question in state: {self.teaching_state}")
        return None
    
    logger.info(f"❓ ANSWERING QUESTION: {question[:50]}...")
    
    # Transition to ANSWERING_QUESTION state
    previous_state = self.teaching_state
    self.teaching_state = TeachingState.ANSWERING_QUESTION
    
    try:
        # STEP 1: Retrieve context (reuse existing RAG)
        logger.info("  📖 Retrieving relevant content...")
        context = self._retrieve_context(question, top_k=3)
        
        if not context:
            logger.warning("  ⚠️ No relevant content found")
            answer = self._generate_no_context_answer(question)
        else:
            # STEP 2: Generate answer (reuse existing Ollama)
            logger.info("  🤔 Generating answer...")
            answer = self._generate_qa_answer(question, context)
        
        # STEP 3: Speak answer (reuse existing TTS + chunking)
        if self.voice_enabled and self.tts_engine:
            logger.info("  🔊 Speaking answer...")
            yield from self._speak_answer_with_chunks(answer)
        
        logger.info("  ✓ Question answered")
        return answer
        
    except Exception as e:
        logger.error(f"  ✗ Error answering question: {e}")
        return self._generate_error_answer()
    
    finally:
        # Transition back to INTERRUPTED (ready for resume)
        self.teaching_state = TeachingState.INTERRUPTED
        logger.info("  ✓ State: INTERRUPTED (ready to resume)")
```

---

### 3. Answer Generation Method

**File**: `teaching/autonomous_teacher.py`

**New Method**: `_generate_qa_answer(question: str, context: str) -> str`

```python
def _generate_qa_answer(self, question: str, context: str) -> str:
    """
    Generate a concise answer to student question using RAG.
    
    REUSES EXISTING INFRASTRUCTURE:
    - generate_with_ollama() from rag_engine.py
    - Same Ollama model as teaching
    - Same timeout handling
    
    Args:
        question: Student's question
        context: Retrieved textbook content
    
    Returns:
        Generated answer (2-4 sentences, ~50-100 words)
    """
    prompt = f"""You are a helpful classroom teacher answering a student's question.

STUDENT QUESTION:
{question}

RELEVANT TEXTBOOK CONTENT:
{context}

ANSWER REQUIREMENTS:
- Be concise (2-4 sentences, 50-100 words)
- Use simple, clear language
- Answer directly without preamble
- Base answer ONLY on the textbook content above
- If content doesn't answer the question, say "I don't have enough information in the textbook to answer that"
- DO NOT ask follow-up questions
- DO NOT wait for student response

Now, answer the student's question:"""

    try:
        answer = generate_with_ollama(prompt, model=self.ollama_model)
        return answer.strip()
    except Exception as e:
        logger.error(f"Answer generation failed: {e}")
        return self._generate_error_answer()
```

---

### 4. Answer Speaking Method (Reuses Chunking)

**File**: `teaching/autonomous_teacher.py`

**New Method**: `_speak_answer_with_chunks(answer: str)`

```python
def _speak_answer_with_chunks(self, answer: str):
    """
    Speak answer using existing chunk-based playback.
    
    REUSES PHASE 2 INFRASTRUCTURE:
    - chunk_sentence() for 4-6 word chunks
    - _generate_audio_no_cache() for fresh audio
    - Persistent Piper process (already running)
    - Same interruption checks (can interrupt answer too!)
    
    Yields:
        Progress events for frontend
    """
    import time
    import pygame
    import os
    
    # Split answer into sentences
    sentences = self.tts_engine.get_sentences(answer)
    
    for idx, sentence in enumerate(sentences):
        if not sentence.strip():
            continue
        
        # Check if interrupted (student can interrupt the answer!)
        if self.teaching_state != TeachingState.ANSWERING_QUESTION:
            logger.info(f"  🛑 Answer interrupted at sentence {idx}")
            yield {
                'type': 'answer_interrupted',
                'sentence_index': idx
            }
            break
        
        # Yield sentence start
        yield {
            'type': 'answer_sentence_start',
            'sentence_index': idx,
            'sentence_text': sentence
        }
        
        # REUSE EXISTING CHUNKING LOGIC
        chunks = chunk_sentence(sentence)
        
        for chunk_idx, chunk in enumerate(chunks):
            # Check interruption before each chunk
            if self.teaching_state != TeachingState.ANSWERING_QUESTION:
                break
            
            # Generate audio (reuses persistent Piper!)
            audio_file = self.tts_engine._generate_audio_no_cache(chunk)
            
            if audio_file:
                try:
                    pygame.mixer.music.load(str(audio_file))
                    pygame.mixer.music.play()
                    
                    # Wait for chunk to finish
                    while pygame.mixer.music.get_busy():
                        if self.teaching_state != TeachingState.ANSWERING_QUESTION:
                            pygame.mixer.music.stop()
                            break
                        pygame.time.Clock().tick(100)  # 10ms polling
                    
                    # Cleanup
                    os.unlink(audio_file)
                    
                    # Check after chunk
                    if self.teaching_state != TeachingState.ANSWERING_QUESTION:
                        break
                    
                    time.sleep(0.1)  # Natural pause
                    
                except Exception as e:
                    logger.error(f"Chunk playback failed: {e}")
                    try:
                        os.unlink(audio_file)
                    except:
                        pass
        
        # Yield sentence end
        yield {
            'type': 'answer_sentence_end',
            'sentence_index': idx,
            'sentence_text': sentence
        }
        
        time.sleep(0.2)  # Pause between sentences
    
    # Answer complete
    yield {
        'type': 'answer_complete'
    }
```

---

### 5. Fallback Answers

**File**: `teaching/autonomous_teacher.py`

**New Methods**: Helper methods for edge cases

```python
def _generate_no_context_answer(self, question: str) -> str:
    """Answer when no relevant content is found."""
    return f"""I don't have enough information in the textbook to answer that question about {question}. 
Could you rephrase it, or ask about a topic we've covered in the lessons?"""

def _generate_error_answer(self) -> str:
    """Answer when generation fails."""
    return """I'm having trouble generating an answer right now. 
Let me continue with the lesson, and you can ask again later."""
```

---

## 🌐 API Integration

### New Endpoint

**File**: `api_server.py`

**Endpoint**: `POST /api/teach/question`

```python
@app.route('/api/teach/question', methods=['POST'])
def ask_question():
    """
    Handle student question during teaching session.
    
    REQUEST:
    {
        "question": "Why does light refract?"
    }
    
    RESPONSE (SSE stream):
    - question_received
    - generating_answer
    - answer_ready
    - answer_sentence_start (multiple)
    - answer_sentence_end (multiple)
    - answer_complete
    """
    data = request.get_json()
    question = data.get('question', '').strip()
    
    if not question:
        return jsonify({'error': 'Question is required'}), 400
    
    teacher = app_state.get('current_teacher')
    if not teacher:
        return jsonify({'error': 'No active teaching session'}), 400
    
    # Check state
    if teacher.teaching_state != TeachingState.INTERRUPTED:
        return jsonify({'error': 'Teacher must be interrupted before asking questions'}), 400
    
    def generate():
        """SSE generator for Q&A progress"""
        try:
            # Emit question received
            yield f"data: {json.dumps({'type': 'question_received', 'question': question})}\n\n"
            
            # Generate and speak answer
            for event in teacher.answer_question(question):
                yield f"data: {json.dumps(event)}\n\n"
            
        except Exception as e:
            logger.error(f"Question answering failed: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
    )
```

---

## 🎨 Frontend Integration

### UI Flow

```
1. User clicks "Stop Teaching" 
   → Teaching interrupts (existing flow)
   
2. User types question in new input box
   → Frontend sends POST /api/teach/question
   
3. Teacher generates answer using RAG
   → Frontend displays "Generating answer..."
   
4. Teacher speaks answer in chunks
   → Frontend highlights answer text (like teaching)
   
5. Answer complete
   → Frontend shows "Resume Teaching" button
   
6. User clicks "Resume Teaching"
   → Teaching continues (existing flow)
```

### New UI Elements

**File**: `web/index.html`

```html
<!-- Add after teaching controls -->
<div id="question-panel" class="hidden">
    <h3>Ask a Question</h3>
    <textarea id="question-input" placeholder="Type your question here..."></textarea>
    <button id="ask-button">Ask Question</button>
    
    <div id="answer-display" class="hidden">
        <h4>Teacher's Answer:</h4>
        <p id="answer-text"></p>
    </div>
</div>
```

**File**: `web/app.js`

```javascript
// Show question panel when teaching is interrupted
function onTeachingInterrupted() {
    document.getElementById('question-panel').classList.remove('hidden');
}

// Handle question submission
document.getElementById('ask-button').addEventListener('click', async () => {
    const question = document.getElementById('question-input').value.trim();
    if (!question) return;
    
    // Disable input while processing
    document.getElementById('ask-button').disabled = true;
    document.getElementById('answer-display').classList.remove('hidden');
    document.getElementById('answer-text').textContent = 'Generating answer...';
    
    // Connect to SSE stream
    const eventSource = new EventSource(`/api/teach/question?question=${encodeURIComponent(question)}`);
    
    let answerText = '';
    
    eventSource.addEventListener('message', (event) => {
        const data = JSON.parse(event.data);
        
        switch(data.type) {
            case 'answer_ready':
                answerText = data.answer;
                break;
            
            case 'answer_sentence_start':
                // Highlight current sentence
                highlightAnswerSentence(data.sentence_index);
                break;
            
            case 'answer_complete':
                document.getElementById('answer-text').textContent = answerText;
                document.getElementById('ask-button').disabled = false;
                eventSource.close();
                break;
            
            case 'error':
                document.getElementById('answer-text').textContent = 'Error: ' + data.message;
                document.getElementById('ask-button').disabled = false;
                eventSource.close();
                break;
        }
    });
});
```

---

## 🔄 Integration Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    TEACHING SESSION                          │
│                                                              │
│  [TEACHING] ──interrupt()──> [INTERRUPTED]                  │
│                                    │                         │
│                                    │ answer_question()       │
│                                    ↓                         │
│                          [ANSWERING_QUESTION]                │
│                                    │                         │
│                                    │ (answer complete)       │
│                                    ↓                         │
│                              [INTERRUPTED]                   │
│                                    │                         │
│                                    │ resume()                │
│                                    ↓                         │
│                              [TEACHING]                      │
└─────────────────────────────────────────────────────────────┘
```

---

## ✅ Preservation Checklist

### What DOESN'T Change

- ✅ **Interruption responsiveness**: Still 1-2 seconds (chunk-based)
- ✅ **Persistent Piper**: Process stays alive, reused for answers
- ✅ **Background generation**: Next lesson still generates during teaching
- ✅ **Existing state machine**: TEACHING/INTERRUPTED still work identically
- ✅ **Chunk playback**: Same 4-6 word chunking for answers
- ✅ **Audio synchronization**: Same `audio_stopped` events
- ✅ **RAG retrieval**: Same `_retrieve_context()` method
- ✅ **Ollama generation**: Same `generate_with_ollama()` function
- ✅ **TTS engine**: Same `_generate_audio_no_cache()` method

### What DOES Change (Additions Only)

- ➕ **One new state**: `ANSWERING_QUESTION`
- ➕ **Three new methods**: `answer_question()`, `_generate_qa_answer()`, `_speak_answer_with_chunks()`
- ➕ **Two helper methods**: `_generate_no_context_answer()`, `_generate_error_answer()`
- ➕ **One new API endpoint**: `POST /api/teach/question`
- ➕ **UI elements**: Question input panel and answer display

---

## 🎯 Implementation Phases

### Phase 3.1: Core Q&A (Backend)
1. Extend `TeachingState` enum
2. Implement `answer_question()` method
3. Implement `_generate_qa_answer()` method
4. Implement `_speak_answer_with_chunks()` method
5. Add helper methods for fallbacks
6. **Test**: Q&A works in isolation

### Phase 3.2: API Integration
1. Add `POST /api/teach/question` endpoint
2. Implement SSE streaming for Q&A progress
3. Add state validation (must be INTERRUPTED)
4. **Test**: API endpoint works correctly

### Phase 3.3: Frontend Integration
1. Add question input panel to UI
2. Add answer display area
3. Implement SSE listener for Q&A events
4. Add answer sentence highlighting
5. **Test**: Full flow works end-to-end

### Phase 3.4: Polish & Edge Cases
1. Handle interruption during answer (yes, you can interrupt the answer!)
2. Add loading states and animations
3. Add error handling and user feedback
4. Test with various question types
5. **Test**: Edge cases handled gracefully

---

## 🧪 Testing Strategy

### Unit Tests
- `answer_question()` transitions states correctly
- `_generate_qa_answer()` produces valid answers
- `_speak_answer_with_chunks()` reuses chunking correctly
- Fallback methods return appropriate messages

### Integration Tests
- Q&A works while teaching is interrupted
- Q&A cannot be called during TEACHING state
- Persistent Piper is reused (no restart)
- Background lesson generation continues unaffected

### End-to-End Tests
1. Start teaching session
2. Interrupt teaching
3. Ask question
4. Verify answer is spoken in chunks
5. Resume teaching
6. Verify teaching continues from correct position

### Edge Case Tests
- Ask question with no relevant content
- Ask question while answer is being spoken
- Interrupt answer mid-sentence
- Multiple questions in sequence
- Question during lesson transition

---

## 📊 Performance Impact

| Metric | Before Q&A | After Q&A | Impact |
|--------|-----------|-----------|--------|
| **Teaching speed** | Normal | Normal | ✅ No change |
| **Interruption latency** | 1-2s | 1-2s | ✅ No change |
| **Piper startup** | Once per session | Once per session | ✅ No change |
| **Background generation** | Active | Active | ✅ No change |
| **Memory usage** | Baseline | +~5MB (Q&A state) | ✅ Negligible |
| **Answer generation** | N/A | 2-5s (Ollama) | ℹ️ New feature |
| **Answer speaking** | N/A | 5-15s (depends on length) | ℹ️ New feature |

---

## 🚀 Future Enhancements (Out of Scope)

These are **NOT** part of Phase 3, but could be added later:

1. **Question history**: Save questions and answers for review
2. **Follow-up questions**: Allow multi-turn Q&A conversations
3. **Voice input**: Use Whisper ASR for spoken questions
4. **Wake word detection**: "Excuse me, teacher" to auto-interrupt
5. **Question suggestions**: Suggest relevant questions based on content
6. **Difficulty adjustment**: Tailor answer complexity to student level

---

## 📝 Summary

This design integrates student Q&A into Senku's autonomous teaching system with:

✅ **Minimal changes**: One new state, five new methods  
✅ **Zero breaking changes**: All existing functionality preserved  
✅ **Clean architecture**: Q&A is a special case of interruption  
✅ **Maximum reuse**: RAG, TTS, chunking, Piper all reused  
✅ **Natural flow**: Interrupt → Ask → Answer → Resume  
✅ **Responsive**: Answers can be interrupted just like teaching  
✅ **Production-ready**: Comprehensive error handling and fallbacks  

**The key insight**: Q&A is not a separate feature—it's an extension of the interruption system that reuses all existing infrastructure.

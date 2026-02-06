# Phase 3 Q&A Integration - Quick Start Guide

## 🎯 Goal
Add student question-answering to Senku **without breaking anything**.

---

## 📋 Implementation Checklist

### Step 1: Extend State Machine (5 minutes)

**File**: `teaching/autonomous_teacher.py`

**Line 33-41**: Modify `TeachingState` enum

```python
class TeachingState(Enum):
    """
    Teaching state for interruption control.
    
    TEACHING: Teacher is actively teaching
    INTERRUPTED: Teacher has been interrupted and is paused
    ANSWERING_QUESTION: Teacher is answering a student question  # ADD THIS
    """
    TEACHING = "teaching"
    INTERRUPTED = "interrupted"
    ANSWERING_QUESTION = "answering_question"  # ADD THIS
```

---

### Step 2: Add Q&A Methods (30 minutes)

**File**: `teaching/autonomous_teacher.py`

**Add after line 1138** (after `resume()` method):

```python
def answer_question(self, question: str):
    """Answer student question using RAG + chunked TTS."""
    if self.teaching_state != TeachingState.INTERRUPTED:
        logger.warning("Must interrupt teaching before asking questions")
        return
    
    logger.info(f"❓ Question: {question[:50]}...")
    self.teaching_state = TeachingState.ANSWERING_QUESTION
    
    try:
        # Retrieve context
        context = self._retrieve_context(question, top_k=3)
        
        # Generate answer
        if context:
            answer = self._generate_qa_answer(question, context)
        else:
            answer = self._generate_no_context_answer(question)
        
        # Speak answer in chunks
        if self.voice_enabled and self.tts_engine:
            yield from self._speak_answer_with_chunks(answer)
        
        yield {'type': 'answer_complete', 'answer': answer}
        
    except Exception as e:
        logger.error(f"Q&A error: {e}")
        yield {'type': 'error', 'message': str(e)}
    
    finally:
        self.teaching_state = TeachingState.INTERRUPTED

def _generate_qa_answer(self, question: str, context: str) -> str:
    """Generate concise answer using Ollama."""
    prompt = f"""You are a helpful teacher answering a student's question.

QUESTION: {question}

TEXTBOOK CONTENT:
{context}

Provide a concise answer (2-4 sentences, 50-100 words).
Base your answer ONLY on the textbook content above.
If the content doesn't answer the question, say so.

Answer:"""
    
    from teaching.rag_engine import generate_with_ollama
    return generate_with_ollama(prompt, model=self.ollama_model).strip()

def _speak_answer_with_chunks(self, answer: str):
    """Speak answer using existing chunk infrastructure."""
    import time
    import pygame
    import os
    
    sentences = self.tts_engine.get_sentences(answer)
    
    for idx, sentence in enumerate(sentences):
        if self.teaching_state != TeachingState.ANSWERING_QUESTION:
            yield {'type': 'answer_interrupted'}
            break
        
        yield {
            'type': 'answer_sentence_start',
            'sentence_index': idx,
            'sentence_text': sentence
        }
        
        # Reuse existing chunking
        chunks = chunk_sentence(sentence)
        
        for chunk in chunks:
            if self.teaching_state != TeachingState.ANSWERING_QUESTION:
                break
            
            audio_file = self.tts_engine._generate_audio_no_cache(chunk)
            if audio_file:
                try:
                    pygame.mixer.music.load(str(audio_file))
                    pygame.mixer.music.play()
                    
                    while pygame.mixer.music.get_busy():
                        if self.teaching_state != TeachingState.ANSWERING_QUESTION:
                            pygame.mixer.music.stop()
                            break
                        pygame.time.Clock().tick(100)
                    
                    os.unlink(audio_file)
                    time.sleep(0.1)
                except Exception as e:
                    logger.error(f"Chunk error: {e}")
                    try:
                        os.unlink(audio_file)
                    except:
                        pass
        
        yield {
            'type': 'answer_sentence_end',
            'sentence_index': idx
        }
        time.sleep(0.2)

def _generate_no_context_answer(self, question: str) -> str:
    """Fallback when no relevant content found."""
    return f"I don't have enough information in the textbook to answer that question. Could you rephrase it?"
```

---

### Step 3: Add API Endpoint (15 minutes)

**File**: `api_server.py`

**Add after line 396** (after `pause_teaching()` endpoint):

```python
@app.route('/api/teach/question', methods=['POST'])
def ask_question():
    """Handle student question during interrupted teaching."""
    data = request.get_json()
    question = data.get('question', '').strip()
    
    if not question:
        return jsonify({'error': 'Question required'}), 400
    
    teacher = app_state.get('current_teacher')
    if not teacher:
        return jsonify({'error': 'No active session'}), 400
    
    if teacher.teaching_state != TeachingState.INTERRUPTED:
        return jsonify({'error': 'Must interrupt teaching first'}), 400
    
    def generate():
        try:
            yield f"data: {json.dumps({'type': 'question_received', 'question': question})}\n\n"
            
            for event in teacher.answer_question(question):
                yield f"data: {json.dumps(event)}\n\n"
        
        except Exception as e:
            logger.error(f"Q&A failed: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'}
    )
```

**Don't forget to import** at the top:
```python
from teaching.autonomous_teacher import TeachingState
```

---

### Step 4: Add Frontend UI (20 minutes)

**File**: `web/index.html`

**Add after teaching controls** (around line 80):

```html
<!-- Question Panel (shown when interrupted) -->
<div id="question-panel" class="question-panel hidden">
    <h3>💬 Ask a Question</h3>
    <textarea 
        id="question-input" 
        placeholder="Type your question about the lesson..."
        rows="3"
    ></textarea>
    <button id="ask-button" class="btn-primary">Ask Teacher</button>
    
    <div id="answer-display" class="answer-display hidden">
        <h4>📝 Teacher's Answer:</h4>
        <p id="answer-text"></p>
    </div>
</div>
```

**File**: `web/styles.css`

**Add at the end**:

```css
.question-panel {
    background: #f8f9fa;
    border: 2px solid #007bff;
    border-radius: 8px;
    padding: 20px;
    margin-top: 20px;
}

.question-panel textarea {
    width: 100%;
    padding: 10px;
    border: 1px solid #ddd;
    border-radius: 4px;
    font-size: 14px;
    margin-bottom: 10px;
}

.answer-display {
    background: #e7f3ff;
    border-left: 4px solid #007bff;
    padding: 15px;
    margin-top: 15px;
    border-radius: 4px;
}

.answer-display h4 {
    margin-top: 0;
    color: #007bff;
}
```

**File**: `web/app.js`

**Add Q&A handling** (around line 200):

```javascript
// Show question panel when interrupted
function showQuestionPanel() {
    document.getElementById('question-panel').classList.remove('hidden');
}

function hideQuestionPanel() {
    document.getElementById('question-panel').classList.add('hidden');
    document.getElementById('answer-display').classList.add('hidden');
    document.getElementById('question-input').value = '';
}

// Handle question submission
document.getElementById('ask-button').addEventListener('click', async () => {
    const question = document.getElementById('question-input').value.trim();
    if (!question) {
        alert('Please enter a question');
        return;
    }
    
    const askButton = document.getElementById('ask-button');
    const answerDisplay = document.getElementById('answer-display');
    const answerText = document.getElementById('answer-text');
    
    // Disable input
    askButton.disabled = true;
    askButton.textContent = 'Generating answer...';
    answerDisplay.classList.remove('hidden');
    answerText.textContent = 'Thinking...';
    
    try {
        const response = await fetch('/api/teach/question', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({question})
        });
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullAnswer = '';
        
        while (true) {
            const {done, value} = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const data = JSON.parse(line.slice(6));
                    
                    switch(data.type) {
                        case 'answer_sentence_start':
                            answerText.textContent = data.sentence_text;
                            break;
                        
                        case 'answer_complete':
                            fullAnswer = data.answer;
                            answerText.textContent = fullAnswer;
                            break;
                        
                        case 'error':
                            answerText.textContent = 'Error: ' + data.message;
                            break;
                    }
                }
            }
        }
    } catch (error) {
        answerText.textContent = 'Error: ' + error.message;
    } finally {
        askButton.disabled = false;
        askButton.textContent = 'Ask Teacher';
    }
});

// Update stop button handler to show question panel
// Find the existing stop button handler and add:
function onTeachingStopped() {
    // ... existing code ...
    showQuestionPanel();  // ADD THIS
}
```

---

## 🧪 Testing Steps

### 1. Basic Flow Test
```bash
# Start server
python api_server.py

# In browser:
1. Upload PDF
2. Start teaching
3. Click "Stop Teaching"
4. Type question: "What is photosynthesis?"
5. Click "Ask Teacher"
6. Verify answer is spoken in chunks
7. Click "Resume Teaching"
```

### 2. Edge Case Tests
- Ask question with no relevant content
- Interrupt answer mid-sentence (click Stop while speaking)
- Ask multiple questions in sequence
- Resume teaching after Q&A

---

## ✅ Success Criteria

- ✅ Question panel appears when teaching is interrupted
- ✅ Answer is generated using RAG (retrieves from textbook)
- ✅ Answer is spoken in 4-6 word chunks (same as teaching)
- ✅ Persistent Piper is reused (no restart)
- ✅ Can interrupt answer just like teaching
- ✅ Resume teaching works after Q&A
- ✅ Background lesson generation unaffected

---

## 🐛 Common Issues

### Issue: "Must interrupt teaching first"
**Solution**: Click "Stop Teaching" before asking question

### Issue: Answer not spoken
**Solution**: Check that voice is enabled and Piper is running

### Issue: "No relevant content found"
**Solution**: Question may be outside textbook scope - try rephrasing

### Issue: Piper process crashes
**Solution**: Check `PHASE2.1_AUDIO_FRAMING_FIX.md` - ensure WAV mode is used

---

## 📊 Performance Expectations

| Action | Expected Time |
|--------|--------------|
| Question submission | Instant |
| Answer generation | 2-5 seconds (Ollama) |
| Answer speaking | 5-15 seconds (depends on length) |
| Interruption response | 1-2 seconds (chunk boundary) |

---

## 🚀 Next Steps After Implementation

1. Test with various question types
2. Add question history (optional)
3. Improve answer quality with better prompts
4. Add voice input for questions (Whisper ASR)
5. Add wake word detection ("Excuse me, teacher")

---

## 📝 Files Modified Summary

| File | Changes | Lines Added |
|------|---------|-------------|
| `teaching/autonomous_teacher.py` | +3 methods, +1 state | ~120 |
| `api_server.py` | +1 endpoint | ~30 |
| `web/index.html` | +1 panel | ~15 |
| `web/styles.css` | +3 classes | ~25 |
| `web/app.js` | +2 functions | ~60 |

**Total**: ~250 lines of code, **zero breaking changes**

---

**Ready to implement? Start with Step 1 and work through sequentially. Each step is independent and can be tested before moving to the next.**

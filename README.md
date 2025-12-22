# AI Tutor System - Choose Your Mode

## 🎓 Two Teaching Modes Available

This system offers **TWO MODES** of AI-powered teaching:

---

## 🔹 Mode 1: Topic-Based AI Tutor (Original)

**Best for**: Specific topic queries, quick explanations, targeted learning

### How it works:
1. Upload PDF textbook
2. **You** enter a topic (e.g., "Photosynthesis")
3. AI generates a lecture on that topic
4. Repeat for other topics as needed

### Launch:
```bash
python app.py
```

### Features:
- ✅ On-demand topic teaching
- ✅ User controls what to learn
- ✅ Quick, focused explanations
- ✅ Offline mode (Ollama) or LLM mode (Gemini/OpenAI)
- ✅ Lecture caching

### Use when:
- You know what topic you want to learn
- You need quick explanations
- You want to jump to specific sections
- You're reviewing specific concepts

---

## 🤖 Mode 2: Autonomous AI Teacher (NEW!)

**Best for**: Complete textbook coverage, systematic learning, self-paced courses

### How it works:
1. Upload PDF textbook
2. AI **automatically** extracts curriculum
3. AI teaches **entire textbook** chapter-by-chapter
4. **NO user input required** - fully autonomous!

### Launch:
```bash
python autonomous_teacher.py
```

### Features:
- ✅ **Fully autonomous** - teaches entire curriculum
- ✅ **Human-like teacher speech** - conversational, patient
- ✅ **Sequential teaching** - logical chapter-by-chapter
- ✅ **Complete coverage** - no topics missed
- ✅ **Offline capable** - works with Ollama
- ✅ **Auto-saves lectures** - all lectures saved to disk

### Use when:
- You want to learn an entire textbook
- You prefer systematic, sequential learning
- You want complete curriculum coverage
- You're self-studying a full course
- You want a "virtual teacher" experience

---

## 📊 Quick Comparison

| Feature | Topic-Based Tutor | Autonomous Teacher |
|---------|-------------------|-------------------|
| **User Input** | Required (enter topics) | None (fully automatic) |
| **Teaching Style** | On-demand Q&A | Sequential curriculum |
| **Coverage** | Specific topics | Entire textbook |
| **Best For** | Quick queries | Complete courses |
| **Teaching Mode** | Reactive | Proactive |
| **Lecture Style** | Focused explanations | Full classroom lectures |
| **Curriculum** | User-defined | Auto-extracted |

---

## 🚀 Quick Start

### For Topic-Based Learning:
```bash
# 1. Start Ollama (for offline teaching)
ollama serve

# 2. Launch topic-based tutor
python app.py

# 3. Upload PDF and enter topics
```

### For Autonomous Teaching:
```bash
# 1. Start Ollama (required)
ollama serve

# 2. Launch autonomous teacher
python autonomous_teacher.py

# 3. Upload PDF and watch it teach!
```

---

## 📚 Documentation

### Topic-Based Tutor:
- `QUICK_START.md` - Usage guide
- `REFACTORING_SUMMARY.md` - Technical details
- `IMPLEMENTATION_COMPLETE.md` - Feature summary

### Autonomous Teacher:
- `AUTONOMOUS_TEACHER_GUIDE.md` - Complete guide
- `AUTONOMOUS_IMPLEMENTATION_COMPLETE.md` - Technical summary

---

## 🎯 Which Mode Should I Use?

### Choose **Topic-Based Tutor** if you:
- ❓ Know exactly what you want to learn
- ❓ Need quick explanations for specific topics
- ❓ Want to jump around the textbook
- ❓ Prefer to control the learning pace and order

### Choose **Autonomous Teacher** if you:
- 📚 Want to learn an entire textbook systematically
- 📚 Prefer a structured, sequential approach
- 📚 Want complete curriculum coverage
- 📚 Like the experience of a "virtual classroom"
- 📚 Are self-studying a full course

---

## 💡 Pro Tip: Use Both!

You can use **both modes** with the same PDF:

1. **First**: Use **Autonomous Teacher** to get complete coverage
   - Teaches entire curriculum
   - Saves all lectures to `lectures/autonomous/`

2. **Then**: Use **Topic-Based Tutor** for review
   - Go back to specific topics
   - Get quick refreshers
   - Clarify specific concepts

---

## 🛠️ System Requirements

### Both Modes:
- Python 3.8+
- Ollama installed and running
- Gemini API key (for embeddings, one-time per PDF)

### Installation:
```bash
# Install dependencies
pip install -r requirements.txt

# Install Ollama
# Download from: https://ollama.ai

# Pull Mistral model
ollama pull mistral

# Set API key in .env
GEMINI_API_KEY=your_key_here
```

---

## 🎓 Example Workflows

### Workflow 1: Learning a New Subject
```
1. Use Autonomous Teacher
   - Upload biology textbook
   - Let AI teach all chapters
   - Review saved lectures

2. Use Topic-Based Tutor for review
   - Query specific topics
   - Get quick refreshers
```

### Workflow 2: Exam Preparation
```
1. Use Autonomous Teacher
   - Upload exam syllabus textbook
   - Get complete coverage
   - All topics taught systematically

2. Use Topic-Based Tutor for weak areas
   - Focus on difficult topics
   - Get additional explanations
```

### Workflow 3: Quick Reference
```
1. Use Topic-Based Tutor only
   - Upload reference textbook
   - Query topics as needed
   - Fast, on-demand learning
```

---

## 📞 Support

- Check documentation files for detailed guides
- Run test scripts to verify setup:
  - `python test_ollama.py` (for topic-based)
  - `python test_autonomous_teacher.py` (for autonomous)
- Ensure Ollama is running: `curl http://localhost:11434/api/tags`

---

## 🎉 Ready to Start!

Choose your mode and start learning:

**Topic-Based**: `python app.py`
**Autonomous**: `python autonomous_teacher.py`

Happy learning! 🎓

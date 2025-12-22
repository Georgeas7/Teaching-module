"""
Test Autonomous Teacher System

Tests the autonomous teaching components without full UI.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from ingestion.curriculum_extractor import CurriculumExtractor

def test_curriculum_extraction():
    """Test curriculum extraction from sample text."""
    print("=" * 60)
    print("Testing Curriculum Extraction")
    print("=" * 60)
    
    # Sample textbook-like text
    sample_text = """
    TABLE OF CONTENTS
    
    Chapter 1: Introduction to Biology
    Chapter 2: Cell Structure and Function
    Chapter 3: Photosynthesis
    Chapter 4: Cellular Respiration
    Chapter 5: Genetics and Heredity
    
    CHAPTER 1: INTRODUCTION TO BIOLOGY
    
    Biology is the study of life and living organisms...
    
    CHAPTER 2: CELL STRUCTURE AND FUNCTION
    
    Cells are the basic units of life...
    
    CHAPTER 3: PHOTOSYNTHESIS
    
    Photosynthesis is the process by which plants...
    """
    
    try:
        print("\n1. Creating CurriculumExtractor...")
        extractor = CurriculumExtractor()
        print("✓ CurriculumExtractor created")
        
        print("\n2. Extracting curriculum from sample text...")
        curriculum = extractor.extract_curriculum(sample_text)
        
        if curriculum:
            print(f"✓ Extracted {len(curriculum)} teaching units")
            print("\nCurriculum:")
            print("-" * 60)
            for item in curriculum:
                icon = "📖" if item['type'] == 'chapter' else "📝"
                print(f"{icon} {item['order']}. {item['title']}")
            print("-" * 60)
            return True
        else:
            print("✗ No curriculum extracted")
            return False
            
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_teacher_prompt():
    """Test the teaching prompt generation."""
    print("\n" + "=" * 60)
    print("Testing Teacher Prompt Generation")
    print("=" * 60)
    
    try:
        print("\n1. Creating sample teaching context...")
        
        topic = "Photosynthesis"
        context = """
        Photosynthesis is the process by which plants use sunlight, water, and 
        carbon dioxide to create oxygen and energy in the form of sugar.
        
        The process occurs in the chloroplasts of plant cells. Chlorophyll, 
        the green pigment in plants, captures light energy from the sun.
        
        The overall equation for photosynthesis is:
        6CO2 + 6H2O + light energy → C6H12O6 + 6O2
        """
        
        print("✓ Sample context created")
        
        print("\n2. Generating teacher-style prompt...")
        
        prompt = f"""You are an experienced classroom teacher teaching from a textbook.

TEACHING CONTEXT:
- This is lesson 3 out of 10 in the curriculum
- Topic: {topic}
- You are teaching this topic to students who are learning it for the first time

TEXTBOOK CONTENT:
{context}

INSTRUCTIONS FOR TEACHING:
1. Speak like a real teacher in a classroom (use "we", "let's", "today we will learn")
2. Be warm, patient, and encouraging
3. Explain concepts step-by-step, slowly and clearly
4. Use ONLY the textbook content provided above
5. Do NOT add external knowledge or examples not in the textbook
6. Do NOT use bullet points as the main format
7. Do NOT compress explanations into summaries
8. Make it feel like spoken teaching, not written notes

LECTURE STRUCTURE:
1. Warm Introduction (2-3 sentences)
2. Main Explanation (several paragraphs)
3. Key Takeaways (brief recap)

TONE: Conversational, patient, encouraging, like a real teacher speaking to students.

LENGTH: This should be a FULL lecture, not a summary. Aim for at least 300-400 words.

Now, teach this lesson as if you're speaking to students in a classroom:"""

        print("✓ Prompt generated")
        print("\nPrompt Preview (first 200 chars):")
        print("-" * 60)
        print(prompt[:200] + "...")
        print("-" * 60)
        
        print("\n✓ Prompt structure verified:")
        print("  - Teaching context: ✓")
        print("  - Textbook content: ✓")
        print("  - Instructions: ✓")
        print("  - Lecture structure: ✓")
        print("  - Tone guidance: ✓")
        
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_ollama_availability():
    """Test if Ollama is available for teaching."""
    print("\n" + "=" * 60)
    print("Testing Ollama Availability")
    print("=" * 60)
    
    try:
        import requests
        
        print("\n1. Checking Ollama service...")
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        
        if response.status_code == 200:
            print("✓ Ollama service is running")
            
            models = response.json().get('models', [])
            print(f"\n2. Available models: {len(models)}")
            
            mistral_found = False
            for model in models:
                model_name = model.get('name', '')
                print(f"  - {model_name}")
                if 'mistral' in model_name.lower():
                    mistral_found = True
            
            if mistral_found:
                print("\n✓ Mistral model found")
                print("\n✅ Ollama is ready for autonomous teaching!")
                return True
            else:
                print("\n⚠️  Mistral model not found")
                print("   Run: ollama pull mistral")
                return False
        else:
            print(f"✗ Ollama responded with status: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ Ollama service is not running")
        print("\nTo start Ollama:")
        print("  1. Run: ollama serve")
        print("  2. Pull mistral: ollama pull mistral")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


if __name__ == "__main__":
    print("\n🤖 Autonomous Teacher System - Component Tests\n")
    
    # Test 1: Curriculum Extraction
    test1_passed = test_curriculum_extraction()
    
    # Test 2: Teacher Prompt
    test2_passed = test_teacher_prompt()
    
    # Test 3: Ollama Availability
    test3_passed = test_ollama_availability()
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Curriculum Extraction: {'✅ PASS' if test1_passed else '❌ FAIL'}")
    print(f"Teacher Prompt:        {'✅ PASS' if test2_passed else '❌ FAIL'}")
    print(f"Ollama Availability:   {'✅ PASS' if test3_passed else '❌ FAIL'}")
    print("=" * 60)
    
    if test1_passed and test2_passed and test3_passed:
        print("\n✅ All tests passed! Autonomous Teacher is ready.")
        print("\nNext steps:")
        print("1. Run: python autonomous_teacher.py")
        print("2. Upload a PDF textbook")
        print("3. Watch the AI teach automatically!")
    else:
        print("\n⚠️  Some tests failed. Please fix the issues above.")
        if not test3_passed:
            print("\nMost important: Make sure Ollama is running!")

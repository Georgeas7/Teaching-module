"""
Audio Cache Manager for Senku

This utility helps you manage the cached audio files from Inworld API.
Since Inworld offers free TTS only for this month, this cache is valuable!

Features:
- View cache statistics
- List all cached audio files
- Clear cache if needed (use with caution!)
- Export cache for backup
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from teaching.tts_engine import TTSEngine
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def show_cache_stats():
    """Display cache statistics with per-PDF breakdown (lesson-level audio)."""
    # Get base cache directory
    base_cache_dir = Path(__file__).parent / "data" / "audio_cache"
    
    if not base_cache_dir.exists():
        print("\n⚠ Audio cache directory doesn't exist yet.")
        print("  Audio will be cached when you start teaching.")
        return
    
    print("\n" + "="*70)
    print("📊 INWORLD AUDIO CACHE STATISTICS (LESSON-LEVEL)")
    print("="*70)
    
    # Find all PDF hash directories
    pdf_dirs = [d for d in base_cache_dir.iterdir() if d.is_dir()]
    
    if not pdf_dirs:
        print("\n⚠ No cached audio files yet.")
        print("  Audio will be cached as you use the system.")
        print()
        return
    
    total_lessons = 0
    total_size = 0
    
    for pdf_dir in sorted(pdf_dirs):
        pdf_hash = pdf_dir.name
        
        # Count lesson directories with audio files
        lesson_dirs = list(pdf_dir.glob("lesson_*/"))
        audio_files = [d / "audio.mp3" for d in lesson_dirs if (d / "audio.mp3").exists()]
        
        if audio_files:
            dir_size = sum(f.stat().st_size for f in audio_files)
            total_lessons += len(audio_files)
            total_size += dir_size
            
            size_mb = dir_size / (1024 * 1024)
            
            # Show PDF hash (truncated) and stats
            hash_display = pdf_hash if len(pdf_hash) <= 16 else f"{pdf_hash[:12]}..."
            print(f"\n📚 PDF: {hash_display}")
            print(f"   Lessons: {len(audio_files):4d} complete lesson audio files")
            print(f"   Size:    {size_mb:6.2f} MB")
            
            # Show lesson breakdown
            if len(audio_files) <= 10:
                for audio_file in sorted(audio_files):
                    lesson_name = audio_file.parent.name
                    file_size_mb = audio_file.stat().st_size / (1024 * 1024)
                    print(f"      • {lesson_name}: {file_size_mb:.2f} MB")
    
    print("\n" + "-"*70)
    print(f"📊 TOTAL ACROSS ALL PDFs:")
    print(f"   PDFs:    {len([d for d in pdf_dirs if list(d.glob('lesson_*/audio.mp3'))])} documents")
    print(f"   Lessons: {total_lessons} complete lessons")
    print(f"   Size:    {total_size / (1024 * 1024):.2f} MB")
    print("="*70)
    
    if total_lessons > 0:
        print(f"\n✓ You have {total_lessons} complete lesson audio files cached!")
        print("  Each lesson = 1 audio file (much cleaner than sentence-level caching)")
        print("  These will be reused automatically when you upload the same PDF.")
        print("  This saves Inworld API calls during the free period!")
    
    print()



def list_cache_files(limit=20):
    """List cached audio files."""
    tts = TTSEngine()
    cache_dir = Path(tts.cache_dir)
    
    cache_files = sorted(
        cache_dir.glob("tts_*.mp3"),
        key=lambda f: f.stat().st_mtime,
        reverse=True
    )
    
    print("\n" + "="*60)
    print(f"CACHED AUDIO FILES (showing {min(limit, len(cache_files))} of {len(cache_files)})")
    print("="*60)
    
    for i, file in enumerate(cache_files[:limit], 1):
        size_kb = file.stat().st_size / 1024
        print(f"{i:3d}. {file.name} ({size_kb:.1f} KB)")
    
    if len(cache_files) > limit:
        print(f"\n... and {len(cache_files) - limit} more files")
    
    print()


def clear_cache():
    """Clear the audio cache (use with caution!)."""
    tts = TTSEngine()
    cache_dir = Path(tts.cache_dir)
    
    cache_files = list(cache_dir.glob("tts_*.mp3"))
    
    if not cache_files:
        print("\n✓ Cache is already empty.")
        return
    
    print(f"\n⚠ WARNING: This will delete {len(cache_files)} cached audio files!")
    print("  These files were fetched from Inworld API during the free period.")
    print("  You may not be able to regenerate them for free later.")
    
    confirm = input("\nType 'DELETE' to confirm: ")
    
    if confirm == "DELETE":
        deleted = 0
        for file in cache_files:
            try:
                file.unlink()
                deleted += 1
            except Exception as e:
                logger.error(f"Failed to delete {file.name}: {e}")
        
        print(f"\n✓ Deleted {deleted} cached audio files.")
    else:
        print("\n✓ Cache deletion cancelled.")


def backup_cache(backup_dir: str = None):
    """Backup the audio cache to a specified directory."""
    import shutil
    from datetime import datetime
    
    tts = TTSEngine()
    cache_dir = Path(tts.cache_dir)
    
    if backup_dir is None:
        backup_dir = Path.cwd() / f"audio_cache_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    else:
        backup_dir = Path(backup_dir)
    
    try:
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        cache_files = list(cache_dir.glob("tts_*.mp3"))
        
        if not cache_files:
            print("\n⚠ No cached files to backup.")
            return
        
        print(f"\n📦 Backing up {len(cache_files)} audio files...")
        print(f"   Destination: {backup_dir}")
        
        for file in cache_files:
            shutil.copy2(file, backup_dir / file.name)
        
        print(f"\n✓ Backup completed successfully!")
        print(f"   {len(cache_files)} files backed up to: {backup_dir}")
        
    except Exception as e:
        logger.error(f"Backup failed: {e}")


def main():
    """Main menu."""
    print("\n" + "="*60)
    print("🎙️  SENKU AUDIO CACHE MANAGER")
    print("="*60)
    print("\nOptions:")
    print("  1. Show cache statistics")
    print("  2. List cached files")
    print("  3. Backup cache")
    print("  4. Clear cache (⚠ use with caution!)")
    print("  5. Exit")
    print()
    
    choice = input("Enter your choice (1-5): ").strip()
    
    if choice == "1":
        show_cache_stats()
    elif choice == "2":
        show_cache_stats()
        list_cache_files()
    elif choice == "3":
        backup_cache()
    elif choice == "4":
        clear_cache()
    elif choice == "5":
        print("\n👋 Goodbye!\n")
        return
    else:
        print("\n⚠ Invalid choice. Please try again.\n")
        main()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted. Goodbye!\n")
    except Exception as e:
        logger.error(f"Error: {e}")

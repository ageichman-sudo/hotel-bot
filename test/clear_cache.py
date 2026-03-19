#!/usr/bin/env python3
"""
Скрипт для очистки кэша векторной базы данных
"""

import os
import shutil
from pathlib import Path

def clear_chroma_cache():
    chroma_path = Path("chroma_db")
    
    if chroma_path.exists():
        print(f"[CLEAR CACHE] Removing chroma_db directory...")
        try:
            shutil.rmtree(chroma_path)
            print(f"[SUCCESS] chroma_db directory removed successfully")
        except Exception as e:
            print(f"[ERROR] Failed to remove chroma_db: {e}")
    else:
        print(f"[INFO] chroma_db directory does not exist, nothing to clear")
    
    # Also check for any other potential cache files
    cache_files = list(Path(".").glob("*.cache")) + list(Path(".").glob("*.db"))
    for cache_file in cache_files:
        if str(cache_file) != "tasks.db":  # Don't remove the tasks database
            try:
                cache_file.unlink()
                print(f"[SUCCESS] Removed cache file: {cache_file}")
            except Exception as e:
                print(f"[ERROR] Failed to remove cache file {cache_file}: {e}")

if __name__ == "__main__":
    clear_chroma_cache()
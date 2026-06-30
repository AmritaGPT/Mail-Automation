import os
import re
from typing import Dict
import config

def ensure_kb_directory():
    """Ensures the knowledge base folder exists."""
    os.makedirs(config.KB_FOLDER, exist_ok=True)

def list_kb_files() -> list:
    """Returns a list of all text files in the knowledge base directory."""
    ensure_kb_directory()
    files = [f for f in os.listdir(config.KB_FOLDER) if f.endswith(".txt")]
    return sorted(files)

def get_kb_context() -> Dict[str, str]:
    """
    Reads all text files in the knowledge base and returns a dictionary
    mapping filenames to their text contents.
    """
    ensure_kb_directory()
    context = {}
    for filename in list_kb_files():
        file_path = os.path.join(config.KB_FOLDER, filename)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                context[filename] = f.read()
        except Exception as e:
            print(f"Error reading knowledge base file {filename}: {e}")
    return context

def sanitize_filename(filename: str) -> str:
    """
    Sanitizes the filename to prevent directory traversal and ensure
    a safe and standard format (only alphanumeric, underscores, hyphens, and .txt extension).
    """
    # Extract only the base name (no directory paths allowed)
    base = os.path.basename(filename)
    
    # Strip everything except alphanumeric, spaces, dots, underscores, and hyphens
    base = re.sub(r"[^\w\s\.-]", "", base)
    
    # Replace spaces with underscores
    base = base.replace(" ", "_")
    
    # Force extension to be .txt
    if not base.endswith(".txt"):
        # Remove any other extension and append .txt
        name_part, _ = os.path.splitext(base)
        base = name_part + ".txt"
        
    return base

def write_kb_file(filename: str, content: str) -> str:
    """
    Writes content to a file in the knowledge base directory.
    Sanitizes the filename first to prevent security risks.
    Returns the absolute path of the written file.
    """
    ensure_kb_directory()
    safe_name = sanitize_filename(filename)
    file_path = os.path.join(config.KB_FOLDER, safe_name)
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
        
    return os.path.abspath(file_path)

def write_kb_index(content: str) -> str:
    """
    Writes the index.md content to the knowledge base folder.
    Returns the absolute path of the written file.
    """
    ensure_kb_directory()
    file_path = os.path.join(config.KB_FOLDER, "index.md")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    return os.path.abspath(file_path)

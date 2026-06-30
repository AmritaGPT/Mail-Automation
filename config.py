import os
import sys
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Check and extract configuration values
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "meta/llama-3.1-70b-instruct")

# Authentication Configuration
AUTH_METHOD = os.getenv("AUTH_METHOD", "oauth2")  # 'password' or 'oauth2'
CLIENT_ID = os.getenv("CLIENT_ID", "08162f7c-0fd2-4200-a84a-f25a4db0b584")  # Thunderbird ID as default
TENANT_ID = os.getenv("TENANT_ID", "ch.amrita.edu")
TOKEN_CACHE_FILE = os.getenv("TOKEN_CACHE_FILE", "token_cache.json")

EMAIL_USER = os.getenv("EMAIL_USER", "amritagpt@ch.amrita.edu")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

IMAP_SERVER = os.getenv("IMAP_SERVER", "outlook.office365.com")
try:
    IMAP_PORT = int(os.getenv("IMAP_PORT", "993"))
except ValueError:
    IMAP_PORT = 993

KB_FOLDER = os.getenv("KB_FOLDER", "knowledge_base")
PDF_ARCHIVE_FOLDER = os.getenv("PDF_ARCHIVE_FOLDER", "extracted_pdfs")
PROCESSED_DB_FILE = os.getenv("PROCESSED_DB_FILE", "processed_emails.json")

def validate_config():
    """Validates that key configurations are present and not placeholders."""
    errors = []
    
    if not NVIDIA_API_KEY:
        errors.append("NVIDIA_API_KEY is not set in the environment or .env file.")
    
    if not EMAIL_USER:
        errors.append("EMAIL_USER is not set in the environment or .env file.")
        
    if AUTH_METHOD == "password":
        if not EMAIL_PASSWORD or EMAIL_PASSWORD == "YOUR_EMAIL_PASSWORD_HERE":
            errors.append(
                "EMAIL_PASSWORD is not set or is still the placeholder 'YOUR_EMAIL_PASSWORD_HERE'.\n"
                "Please update the EMAIL_PASSWORD in the .env file with your Microsoft 365 password."
            )
    elif AUTH_METHOD == "oauth2":
        if not CLIENT_ID:
            errors.append("CLIENT_ID must be configured for OAuth2 authentication.")
        if not TENANT_ID:
            errors.append("TENANT_ID must be configured for OAuth2 authentication.")
            
    if errors:
        print("=== Configuration Error ===", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        print("===========================", file=sys.stderr)
        return False
    return True

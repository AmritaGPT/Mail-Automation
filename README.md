# Microsoft 365 Mail PDF Knowledge Base Integrator

An intelligent, autonomous system that fetches PDF attachments from a specified Microsoft 365 inbox, extracts their text content, and uses the **NVIDIA NIM LLM API** to dynamically construct, update, and manage a text-based knowledge base stored locally in a folder.

## Features

- **Automated Email Syncing**: Connects securely via IMAP to Microsoft 365 (`outlook.office365.com`).
- **Duplicate Prevention**: Keeps track of processed email `Message-IDs` using a local database (`processed_emails.json`) to prevent double-processing.
- **Smart PDF Text Extraction**: Uses `pypdf` to parse and format text from PDF documents.
- **AI-Powered Knowledge Management**: Uses Nvidia's hosted **Llama 3.1 70B Instruct** model via the NIM API to intelligently decide:
  - Whether a new document deserves a dedicated new file in the knowledge base.
  - Whether its content should be merged/updated into an existing file.
  - How to format the contents cleanly for human readability.
- **Execution Flexibility**: Can be run once for manual synchronization or as a continuous background daemon with a customizable polling interval.

---

## Getting Started

### Prerequisites

Ensure you have Python 3.8+ installed on your system.

### 1. Installation

Install the required Python packages:

```bash
pip install -r requirements.txt
```

### 2. Environment Configuration

The application uses standard OAuth2 authentication (Device Code Flow) which supports Multi-Factor Authentication (MFA) and hardware tokens. The configuration is managed in the `.env` file:

```env
# NVIDIA NIM API Settings
NVIDIA_API_KEY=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
NVIDIA_MODEL=meta/llama-3.1-70b-instruct

# Authentication Configuration
AUTH_METHOD=oauth2
CLIENT_ID=f8d98a96-0999-43f5-8af3-69971c7bb423  # Apple Mail Client ID
TENANT_ID=ch.amrita.edu
TOKEN_CACHE_FILE=token_cache.json

# Microsoft 365 IMAP Settings
EMAIL_USER=amritagpt@ch.amrita.edu
IMAP_SERVER=outlook.office365.com
IMAP_PORT=993

# Local Storage Settings
KB_FOLDER=knowledge_base
PDF_ARCHIVE_FOLDER=extracted_pdfs
PROCESSED_DB_FILE=processed_emails.json
```

> [!IMPORTANT]
> **Microsoft 365 Authentication Notes:**
> - When running the program for the first time, it will generate a Microsoft Device login link and a code (e.g., `SY5NYAKXV`).
> - Navigate to `https://login.microsoft.com/device`, enter the code, and sign in using your standard university credentials (and hardware token).
> - Once completed, the secure OAuth2 token will be saved locally to `token_cache.json`. Subsequent runs (or loops) will authenticate automatically in the background using this cache without asking you to sign in again.

---

## How to Run

### Run Once
To fetch, process, and update the knowledge base once:

```bash
python3 sync.py
```

### Run as a Continuous Daemon
To run the sync process in a continuous loop checking for new emails every minute (60 seconds):

```bash
python3 sync.py --loop --interval 60
```

---

## File Structure

- [sync.py](file:///Users/hirthikbalaji/Documents/Projects/Project%20Orca/mail%20integration/sync.py): The main entry point that runs the synchronization cycle.
- [mail_downloader.py](file:///Users/hirthikbalaji/Documents/Projects/Project%20Orca/mail%20integration/mail_downloader.py): Handles IMAP connections, downloads PDF attachments, and marks emails read.
- [pdf_processor.py](file:///Users/hirthikbalaji/Documents/Projects/Project%20Orca/mail%20integration/pdf_processor.py): Extracts plain text from the downloaded PDFs.
- [kb_manager.py](file:///Users/hirthikbalaji/Documents/Projects/Project%20Orca/mail%20integration/kb_manager.py): Performs operations on the knowledge base folder, including listing, sanitizing filenames, and writing files.
- [llm_integrator.py](file:///Users/hirthikbalaji/Documents/Projects/Project%20Orca/mail%20integration/llm_integrator.py): Formulates context prompts and queries the NVIDIA NIM API.
- [config.py](file:///Users/hirthikbalaji/Documents/Projects/Project%20Orca/mail%20integration/config.py): Validates configuration variables loaded from `.env`.
- [requirements.txt](file:///Users/hirthikbalaji/Documents/Projects/Project%20Orca/mail%20integration/requirements.txt): Lists Python library dependencies.
- **`knowledge_base/`**: Folder containing the generated text-based knowledge files.
- **`extracted_pdfs/`**: Folder holding local backups of the processed PDF files.
- **`processed_emails.json`**: File maintaining a registry of already synchronized emails.

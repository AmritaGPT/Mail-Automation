import os
import json
import imaplib
import email
from email.header import decode_header
import re
from typing import List, Dict, Any
import config

def load_processed_emails() -> List[str]:
    """Loads the list of already processed email Message-IDs."""
    if not os.path.exists(config.PROCESSED_DB_FILE):
        return []
    try:
        with open(config.PROCESSED_DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Warning: Failed to load processed emails database: {e}")
        return []

def save_processed_emails(processed_list: List[str]):
    """Saves the list of processed email Message-IDs."""
    try:
        with open(config.PROCESSED_DB_FILE, "w", encoding="utf-8") as f:
            json.dump(processed_list, f, indent=2)
    except Exception as e:
        print(f"Error saving processed emails database: {e}")

def get_email_unique_id(msg) -> str:
    """Generates a unique identifier for an email message."""
    msg_id = msg.get("Message-ID")
    if msg_id:
        return msg_id.strip()
    sender = msg.get("From", "")
    subject = msg.get("Subject", "")
    date = msg.get("Date", "")
    return f"{sender}-{subject}-{date}".strip()

def clean_email_body(body_text: str) -> str:
    """Strips HTML tags and reduces whitespace to clean up email body."""
    cleaned = re.sub(r'<[^>]+>', ' ', body_text)
    cleaned = re.sub(r'\s+', ' ', cleaned)
    return cleaned.strip()

def get_email_body_snippet(msg) -> str:
    """Extracts a text snippet of the email body."""
    body = ""
    try:
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    body = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", errors="ignore")
                    break
                elif content_type == "text/html" and "attachment" not in content_disposition:
                    body = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", errors="ignore")
        else:
            body = msg.get_payload(decode=True).decode(msg.get_content_charset() or "utf-8", errors="ignore")
    except Exception as e:
        print(f"Error parsing email body: {e}")
    return clean_email_body(body)[:1000]

def connect_imap() -> imaplib.IMAP4_SSL:
    """Connects to the IMAP server and returns the authenticated object."""
    print(f"Connecting to IMAP server: {config.IMAP_SERVER}:{config.IMAP_PORT}...")
    mail = imaplib.IMAP4_SSL(config.IMAP_SERVER, config.IMAP_PORT)
    
    if config.AUTH_METHOD == "oauth2":
        import oauth_manager
        access_token = oauth_manager.get_access_token()
        auth_string = f"user={config.EMAIL_USER}\x01auth=Bearer {access_token}\x01\x01"
        mail.authenticate("XOAUTH2", lambda x: auth_string.encode('utf-8'))
        print(f"Successfully authenticated via OAuth2 as {config.EMAIL_USER}")
    else:
        mail.login(config.EMAIL_USER, config.EMAIL_PASSWORD)
        print(f"Successfully authenticated via Password as {config.EMAIL_USER}")
        
    return mail

def fetch_unseen_emails(mail: imaplib.IMAP4_SSL) -> List[Dict[str, Any]]:
    """Fetches list of metadata for all unseen emails in the INBOX."""
    mail.select("INBOX")
    status, search_data = mail.search(None, "UNSEEN")
    if status != "OK":
        raise RuntimeError("Failed to search inbox.")
        
    email_ids = search_data[0].split()
    results = []
    
    for email_id in email_ids:
        res_status, data = mail.fetch(email_id, "(RFC822)")
        if res_status != "OK":
            print(f"Warning: Failed to fetch email ID {email_id}")
            continue
            
        raw_email = data[0][1]
        msg = email.message_from_bytes(raw_email)
        unique_id = get_email_unique_id(msg)
        
        subject = msg.get("Subject", "(No Subject)")
        decoded_subj, encoding = decode_header(subject)[0]
        if isinstance(decoded_subj, bytes):
            subject = decoded_subj.decode(encoding or "utf-8", errors="ignore")
            
        sender = msg.get("From", "(Unknown Sender)")
        decoded_sender, encoding = decode_header(sender)[0]
        if isinstance(decoded_sender, bytes):
            sender = decoded_sender.decode(encoding or "utf-8", errors="ignore")
            
        results.append({
            "email_id": email_id,
            "unique_id": unique_id,
            "subject": subject,
            "sender": sender,
            "msg": msg
        })
    return results

def download_pdfs_from_message(msg, unique_id: str) -> List[Dict[str, str]]:
    """Downloads all PDF attachments from a message, returns paths and filenames."""
    downloaded = []
    os.makedirs(config.PDF_ARCHIVE_FOLDER, exist_ok=True)
    
    for part in msg.walk():
        if part.get_content_maintype() == "multipart":
            continue
        if part.get("Content-Disposition") is None:
            continue
            
        filename = part.get_filename()
        if not filename:
            continue
            
        decoded_filename, encoding = decode_header(filename)[0]
        if isinstance(decoded_filename, bytes):
            filename = decoded_filename.decode(encoding or "utf-8", errors="ignore")
            
        if filename.lower().endswith(".pdf"):
            file_data = part.get_payload(decode=True)
            if not file_data:
                print(f"Warning: Attachment {filename} has no content.")
                continue
                
            sanitized_fn = re.sub(r"[^\w\.-]", "_", filename)
            local_filename = f"{unique_id.replace('<', '').replace('>', '').replace('@', '_')}_{sanitized_fn}"
            local_filename = local_filename[-120:]
            local_path = os.path.join(config.PDF_ARCHIVE_FOLDER, local_filename)
            
            with open(local_path, "wb") as f:
                f.write(file_data)
                
            downloaded.append({
                "local_path": local_path,
                "filename": filename
            })
            
    return downloaded

def mark_seen(mail: imaplib.IMAP4_SSL, email_id: bytes):
    """Marks a single email message as SEEN (read) on the IMAP server."""
    mail.store(email_id, "+FLAGS", "\\Seen")

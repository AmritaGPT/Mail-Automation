import os
import sys
import time
import argparse
from typing import Dict, Any

import config
import pdf_processor
import kb_manager
import mail_downloader
import llm_integrator

def process_single_attachment(local_path: str, filename: str, subject: str, sender: str, body_snippet: str, current_kb: dict) -> bool:
    """
    Processes a single PDF attachment, queries LLM, and updates the KB.
    Returns True if successfully processed, False if there was an error.
    """
    print(f"\nProcessing PDF: {filename}")
    
    # 1. Extract text from PDF
    print("Extracting text from PDF...")
    try:
        pdf_text = pdf_processor.extract_text_from_pdf(local_path)
    except Exception as e:
        print(f"Error extracting text from PDF {filename}: {e}")
        return False
        
    # 2. Query NVIDIA NIM
    print("Querying NVIDIA NIM LLM for knowledge base changes...")
    try:
        result = llm_integrator.ask_nvidia_to_update_kb(
            email_subject=subject,
            email_body=body_snippet,
            pdf_filename=filename,
            pdf_text=pdf_text,
            current_kb=current_kb
        )
    except Exception as e:
        print(f"Error communicating with LLM: {e}")
        return False

    # 3. Apply changes
    modifications = result.get("modifications", [])
    if not modifications:
        print("No actions recommended by LLM.")
        return True
        
    for mod in modifications:
        action = mod.get("action", "none").lower()
        fname = mod.get("filename")
        explanation = mod.get("explanation", "No explanation provided.")
        content = mod.get("content", "")
        
        if action in ["create", "update"]:
            if not fname or not content:
                print(f"Warning: Invalid modification payload: filename or content missing.")
                continue
                
            print(f"Action: {action.upper()} file: {fname}")
            print(f"Explanation: {explanation}")
            
            try:
                written_path = kb_manager.write_kb_file(fname, content)
                print(f"Successfully saved to: {written_path}")
                # Update our in-memory KB copy so subsequent files in this batch 
                # can see the updated files
                current_kb[kb_manager.sanitize_filename(fname)] = content
            except Exception as e:
                print(f"Error saving knowledge base file {fname}: {e}")
                return False
        elif action == "none":
            print(f"Action: NONE. Reason: {explanation}")
        else:
            print(f"Unknown action: {action}")
            
    return True

def run_sync():
    """Runs a single synchronization cycle."""
    if not config.validate_config():
        print("Configuration validation failed. Please check your .env file.")
        sys.exit(1)
        
    print("\n" + "="*50)
    print(f"Starting Sync Cycle at {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*50)
    
    # Load already processed list
    processed_ids = mail_downloader.load_processed_emails()
    
    try:
        # Establish connection
        mail = mail_downloader.connect_imap()
        
        try:
            # Load current knowledge base context
            current_kb = kb_manager.get_kb_context()
            kb_updated = False
            
            # Fetch unread emails
            emails = mail_downloader.fetch_unseen_emails(mail)
            if not emails:
                print("No new unread emails found in inbox.")
            else:
                print(f"Found {len(emails)} unread email(s) in inbox.")
                
                for item in emails:
                    email_id = item["email_id"]
                    unique_id = item["unique_id"]
                    subject = item["subject"]
                    sender = item["sender"]
                    msg = item["msg"]
                    
                    # Double check against local processed database
                    if unique_id in processed_ids:
                        print(f"Email {unique_id} already registered in database. Marking SEEN on server.")
                        mail_downloader.mark_seen(mail, email_id)
                        continue
                        
                    print(f"\nProcessing email: '{subject}' from {sender}")
                    
                    # Extract PDF attachments
                    pdfs = mail_downloader.download_pdfs_from_message(msg, unique_id)
                    if not pdfs:
                        print("No PDF attachments found. Marking email read and processed.")
                        processed_ids.append(unique_id)
                        mail_downloader.save_processed_emails(processed_ids)
                        mail_downloader.mark_seen(mail, email_id)
                        continue
                        
                    print(f"Found {len(pdfs)} PDF attachment(s). Processing...")
                    
                    # Process all PDFs in the email. Only mark as processed if ALL PDFs succeed.
                    email_success = True
                    body_snippet = mail_downloader.get_email_body_snippet(msg)
                    
                    for pdf in pdfs:
                        local_path = pdf["local_path"]
                        filename = pdf["filename"]
                        
                        success = process_single_attachment(
                            local_path=local_path,
                            filename=filename,
                            subject=subject,
                            sender=sender,
                            body_snippet=body_snippet,
                            current_kb=current_kb
                        )
                        
                        if not success:
                            email_success = False
                            break  # Stop processing further attachments for this email, retry later
                            
                    if email_success:
                        print(f"Email {unique_id} processed successfully. Marking read and registering in database.")
                        processed_ids.append(unique_id)
                        mail_downloader.save_processed_emails(processed_ids)
                        mail_downloader.mark_seen(mail, email_id)
                        kb_updated = True
                    else:
                        print(f"Warning: Failed to fully process email {unique_id}. Leaving it unread to retry on next run.")
            
            # Generate or update index if files were updated OR if the index file is missing
            index_file_path = os.path.join(config.KB_FOLDER, "index.md")
            if kb_updated or not os.path.exists(index_file_path):
                if current_kb:
                    print("\nGenerating/updating knowledge base index.md...")
                    try:
                        # Gathers fresh context
                        current_kb = kb_manager.get_kb_context()
                        index_content = llm_integrator.generate_kb_index(current_kb)
                        index_path = kb_manager.write_kb_index(index_content)
                        print(f"Knowledge base index successfully updated: {index_path}")
                    except Exception as e:
                        print(f"Error generating knowledge base index: {e}")
                else:
                    print("\nKnowledge base is empty. Skipping index.md generation.")
            
            print("\nSync cycle complete.")
            
        finally:
            try:
                mail.logout()
            except Exception:
                pass
                
    except Exception as e:
        print(f"\nSync failed with error: {e}", file=sys.stderr)

def main():
    parser = argparse.ArgumentParser(description="M365 Mail PDF Knowledge Base Sync Utility")
    parser.add_argument(
        "--loop", 
        action="store_true", 
        help="Run continuously in a loop"
    )
    parser.add_argument(
        "--interval", 
        type=int, 
        default=60, 
        help="Interval in seconds between syncs when running in a loop (default: 60)"
    )
    args = parser.parse_args()
    
    if args.loop:
        print(f"Starting in loop mode. Interval: {args.interval} seconds.")
        print("Press Ctrl+C to terminate.")
        try:
            while True:
                run_sync()
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\nSync daemon stopped by user.")
    else:
        run_sync()

if __name__ == "__main__":
    main()

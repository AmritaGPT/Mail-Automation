import json
import re
import requests
import config

def ask_nvidia_to_update_kb(email_subject: str, email_body: str, pdf_filename: str, pdf_text: str, current_kb: dict) -> dict:
    """
    Formulates a detailed prompt for the NVIDIA NIM model to analyze the PDF content and 
    existing knowledge base, then request the LLM to update or create files.
    """
    
    # Format the current knowledge base files for the LLM
    kb_files_summary = ""
    if not current_kb:
        kb_files_summary = "The knowledge base is currently EMPTY. No text files exist yet."
    else:
        kb_files_summary = "Here are the files currently in the knowledge base and their contents:\n\n"
        for fname, content in current_kb.items():
            kb_files_summary += f"=== FILE: {fname} ===\n{content}\n=== END OF FILE ===\n\n"
            
    # Formulate the prompt
    prompt = f"""
You are an intelligent Knowledge Base Manager. Your task is to process text extracted from an incoming PDF document and use it to build, modify, or update a text-based knowledge base stored in a folder.

--- EMAIL CONTEXT ---
Subject: {email_subject}
Body Snippet: {email_body}

--- ATTACHED PDF FILE ---
Filename: {pdf_filename}

--- EXTRACTED PDF CONTENT ---
{pdf_text}

--- CURRENT KNOWLEDGE BASE STATE ---
{kb_files_summary}

--- INSTRUCTIONS ---
Analyze the content of the PDF and determine how it should be integrated into the knowledge base:
1. Identify if the information belongs in an existing file (by updating/merging it), or if a new text file (.txt) should be created.
2. If updating an existing file: Do not overwrite it completely unless the new PDF completely replaces it. Instead, MERGE the new information with the existing information in a cohesive, clean, structured, and readable format. Keep existing information intact.
3. If creating a new file: Choose a descriptive, clean filename (lowercase, underscores instead of spaces, ending with .txt).
4. If the PDF contains no valuable information, is empty, or is duplicate, you may choose to take no action (action: "none").
5. Return your decision in a valid JSON format.

Your output must be a single JSON object (within markdown ```json ... ``` tags) with the following structure:
{{
  "modifications": [
    {{
      "action": "create" or "update" or "none",
      "filename": "name_of_file.txt",
      "explanation": "Brief explanation of what changes/additions were made and why",
      "content": "The COMPLETE text contents of the file. If action is 'update', this must be the full merged file contents (existing + new), not just the new addition."
    }}
  ]
}}

Ensure that the output is valid JSON. Double-check that all strings are properly escaped.
"""

    headers = {
        "Authorization": f"Bearer {config.NVIDIA_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": config.NVIDIA_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a professional knowledge management assistant that outputs responses in strict JSON format."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.1,  # Low temperature for highly structured and reliable JSON
        "top_p": 0.7,
        "max_tokens": 4096
    }

    try:
        response = requests.post(
            "https://integrate.api.nvidia.com/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=90
        )
        
        if response.status_code != 200:
            raise RuntimeError(f"NVIDIA API Error (Status {response.status_code}): {response.text}")
            
        result = response.json()
        model_output = result["choices"][0]["message"]["content"]
        
        # Parse the JSON from model response
        return extract_json_from_text(model_output)
        
    except Exception as e:
        raise RuntimeError(f"NVIDIA LLM Integration failed: {str(e)}")

def extract_json_from_text(text: str) -> dict:
    """
    Extracts and parses JSON from text, accommodating common LLM output variants.
    """
    # Clean text from potential surrounding whitespace
    text_clean = text.strip()
    
    # Try parsing directly first
    try:
        return json.loads(text_clean)
    except json.JSONDecodeError:
        pass
        
    # Search for markdown json block
    match = re.search(r"```json\s*(\{.*?\})\s*```", text_clean, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
            
    # Search for any outer curly braces
    match = re.search(r"(\{.*\})", text_clean, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
            
    raise ValueError(f"Could not extract valid JSON from model response: {text[:500]}...")


def generate_kb_index(current_kb: dict) -> str:
    """
    Formulates a prompt for NVIDIA NIM to generate a beautifully structured index.md file 
    cataloging all text documents in the knowledge base.
    """
    import time
    
    # Format the current knowledge base files for the LLM
    kb_files_summary = ""
    for fname, content in current_kb.items():
        kb_files_summary += f"=== FILE: {fname} ===\n{content}\n=== END OF FILE ===\n\n"
        
    prompt = f"""
You are a Knowledge Base Indexer. Your task is to generate a beautifully designed, highly professional 'index.md' index file that catalogs all files in the knowledge base.

Here are the text files currently in the knowledge base and their contents:
{kb_files_summary}

Generate a comprehensive 'index.md' document in Github-style Markdown. The document must include:
1. A premium header/title (e.g., "Project Orca Knowledge Base Index").
2. General catalog statistics (Total documents, last index generation time: {time.strftime('%Y-%m-%d %H:%M:%S')}).
3. A structured table mapping each file to its Category, a 1-2 sentence detailed Synopsis, and its Last Updated date.
4. Categorized sections (grouping files under logical headers like 'Deployment Reports', 'Developer Guides', etc.) with clickable Markdown links to the files (e.g., `[project_orca_deployment_report.txt](project_orca_deployment_report.txt)`).
5. A search and utilization guide.

Return only the raw markdown content of the index.md file. Do not wrap it in JSON, and do not include any other conversational filler text.
"""

    headers = {
        "Authorization": f"Bearer {config.NVIDIA_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": config.NVIDIA_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a professional documentation assistant that outputs raw markdown files."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.2,
        "top_p": 0.7,
        "max_tokens": 4096
    }

    try:
        response = requests.post(
            "https://integrate.api.nvidia.com/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=90
        )
        
        if response.status_code != 200:
            raise RuntimeError(f"NVIDIA API Error (Status {response.status_code}): {response.text}")
            
        result = response.json()
        model_output = result["choices"][0]["message"]["content"]
        
        # Clean potential surrounding markdown blocks if LLM accidentally wrapped it in ```markdown
        cleaned_output = model_output.strip()
        if cleaned_output.startswith("```markdown"):
            cleaned_output = cleaned_output[11:]
        elif cleaned_output.startswith("```"):
            cleaned_output = cleaned_output[3:]
            
        if cleaned_output.endswith("```"):
            cleaned_output = cleaned_output[:-3]
            
        return cleaned_output.strip()
        
    except Exception as e:
        raise RuntimeError(f"NVIDIA LLM Indexing failed: {str(e)}")

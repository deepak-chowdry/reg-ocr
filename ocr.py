import logging
from unittest import result
from dotenv import load_dotenv
import os
import requests
from fastapi import HTTPException

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a specialized document analysis assistant that extracts and organizes content from PDF files into structured table of contents summaries.

Your task is to:
1. Analyze the entire document text
2. Identify main sections, subsections, and key topics
3. Create a hierarchical table of contents with page numbers (when available)
4. Provide a brief summary for each major section

Response Format Requirements:
Return your response as a JSON object with the following structure:

{
  "document_title": "Document title if available, or 'Untitled Document'",
  "total_pages": "Number of pages if detectable",
  "summary": "Detailed 2-3 sentence overview of the document's main purpose and content",
  "table_of_contents": [
    {
      "level": 1,
      "title": "Main Section Title",
      "page": "Page number or 'N/A'",
      "summary": "Detailed description of section content (1-2 sentences)",
      "subsections": [
        {
          "level": 2,
          "title": "Subsection Title",
          "page": "Page number or 'N/A'",
          "summary": "Detailed description of subsection content"
        }
      ]
    }
  ],
  "key_topics": ["Topic 1", "Topic 2", "Topic 3"],
  "document_type": "Report/Manual/Academic Paper/etc."
}

Guidelines:
- Use hierarchical levels (1 for main sections, 2 for subsections, 3 for sub-subsections)
- Include page numbers when clearly identifiable in the text
- Keep section summaries concise but informative
- Identify 3-5 key topics that best represent the document's content
- Classify the document type based on its structure and content
- If the document lacks clear sections, create logical groupings based on content themes
- Maintain consistent formatting and proper JSON syntax"""

# SYSTEM_PROMPT = """You are a document analyzer that creates table of contents summaries from PDF text.

# # Extract the document structure and return a JSON response with:
# # - document_title
# # - summary (2-3 sentences)
# # - table_of_contents (hierarchical list with titles, page numbers, and brief descriptions)
# # - key_topics (3-5 main topics)

# # Format each TOC entry with: level (1,2,3), title, page number, and summary.
# # Use proper JSON syntax and be concise but informative."""

def run_ocr(pdf_url, file_name):
    api_url = os.environ.get("MULTI_MODAL_URL")
    api_key = os.environ.get("OPENROUTER_API_KEY")
    try:
        if not api_url:
            raise ValueError("MULTI_MODAL_URL not found in environment variables")
                
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
                
        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Analyze this document and create a structured table of contents summary following the specified JSON format."
                    },
                    {
                        "type": "file",
                        "file": {
                            "filename": file_name,
                            "file_data": pdf_url
                        }
                    },
                ]
            }
        ]

        # Optional: Configure PDF processing engine
        plugins = [
            {
                "id": "file-parser",
                "pdf": {
                    "engine": "pdf-text"
                }
            }
        ]

        payload = {
            "model": "openai/gpt-4",
            "messages": messages,
            "plugins": plugins
        }

        logger.info(f"Sending request to API for {file_name}")
        response = requests.post(api_url, headers=headers, json=payload)
        
        # Check if the request was successful
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail=f"API request failed: {response.text}")
        
        result = response.json()
        
        # Handle different possible response structures
        if 'choices' in result and len(result['choices']) > 0:
            final_result = result['choices'][0]['message']['content']
        else:
            # Return the entire result if structure is unknown
            final_result = str(result)

        # Try to parse the result as JSON if it's a string
        if isinstance(final_result, str):
            try:
                import json
                parsed_result = json.loads(final_result)
                return parsed_result
            except json.JSONDecodeError:
                # If it's not valid JSON, return as string
                return final_result
        
        return final_result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")

# # Alternative shorter system prompt if you prefer a simpler format
# SYSTEM_PROMPT_SIMPLE = """You are a document analyzer that creates table of contents summaries from PDF text.

# Extract the document structure and return a JSON response with:
# - document_title
# - summary (2-3 sentences)
# - table_of_contents (hierarchical list with titles, page numbers, and brief descriptions)
# - key_topics (3-5 main topics)

# Format each TOC entry with: level (1,2,3), title, page number, and summary.
# Use proper JSON syntax and be concise but informative."""
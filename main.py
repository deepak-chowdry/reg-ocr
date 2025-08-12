import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import logging
from cloudflare import clean_up_file, upload_to_cloudflare
from ocr import run_ocr
import tempfile


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

class PDFRequest(BaseModel):
    file_url: str
    file_name: str
    

@app.post("/process-pdf")
async def process_pdf(request: PDFRequest):
    """
    Endpoint that accepts a PDF URL and returns success text.
    
    Args:
        request: PDFRequest containing the PDF URL
    
    Returns:
        dict: Success message
    """
    try:
        logger.info("Starting OCR processing...")
        ocr_result = run_ocr(request.file_url, request.file_name)

        logger.info("OCR result:", ocr_result)

        result_data = {
            "file_name": request.file_name,
            "ocr_result": ocr_result
        }
        
        logger.info("Saving result to JSON file")
        temp_file = tempfile.NamedTemporaryFile(suffix=".json", delete=False)
        with open(temp_file.name, "w") as f:
            json.dump(result_data, f, indent=2)

        logger.info("Uploading result to Cloudflare")
        cloudflare_url = upload_to_cloudflare(temp_file.name)
        clean_up_file(temp_file.name)

        logger.info("Completed OCR processing")
               
        return {
            "status": "success",
            "result": cloudflare_url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "PDF OCR API",
        "endpoints": {
            "POST /process-pdf": "Submit a PDF URL for processing"
        }
    }

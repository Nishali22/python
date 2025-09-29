import os
import uuid
from typing import List, Dict, Any, Optional
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import logging
import aiofiles
import PyPDF2
from docx import Document as DocxDocument
import io

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class QueryRequest(BaseModel):
    query: str
    resume_id: Optional[str] = None

class QueryResponse(BaseModel):
    query: str
    response: str
    resume_id: Optional[str] = None

class UploadResponse(BaseModel):
    message: str
    resume_id: str
    filename: str
    file_size: int

class ResumeInfo(BaseModel):
    resume_id: str
    filename: str
    upload_time: str
    file_size: int

class SimpleResumeQASystem:
    def __init__(self):
        self.resumes = {}  # Store resume text content
        self.resume_info = {}  # Store resume metadata
        self.upload_dir = Path("uploaded_resumes")
        self.upload_dir.mkdir(exist_ok=True)
        
        logger.info("Simple Resume QA System initialized successfully")
    
    def extract_text_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF file"""
        try:
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Error reading PDF: {str(e)}")
    
    def extract_text_from_docx(self, file_content: bytes) -> str:
        """Extract text from DOCX file"""
        try:
            doc = DocxDocument(io.BytesIO(file_content))
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text
        except Exception as e:
            logger.error(f"Error extracting text from DOCX: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Error reading DOCX: {str(e)}")
    
    def extract_text_from_txt(self, file_content: bytes) -> str:
        """Extract text from TXT file"""
        try:
            return file_content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                return file_content.decode('latin-1')
            except Exception as e:
                logger.error(f"Error decoding text file: {str(e)}")
                raise HTTPException(status_code=400, detail=f"Error reading text file: {str(e)}")
    
    def extract_text_from_file(self, file_content: bytes, filename: str) -> str:
        """Extract text from uploaded file based on file extension"""
        file_ext = Path(filename).suffix.lower()
        
        if file_ext == '.pdf':
            return self.extract_text_from_pdf(file_content)
        elif file_ext in ['.docx', '.doc']:
            return self.extract_text_from_docx(file_content)
        elif file_ext == '.txt':
            return self.extract_text_from_txt(file_content)
        else:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file format: {file_ext}. Supported formats: PDF, DOCX, TXT"
            )
    
    async def upload_resume(self, file: UploadFile) -> str:
        """Upload and process resume file"""
        try:
            # Generate unique resume ID
            resume_id = str(uuid.uuid4())
            
            # Read file content
            file_content = await file.read()
            
            # Extract text from file
            text_content = self.extract_text_from_file(file_content, file.filename)
            
            if not text_content.strip():
                raise HTTPException(status_code=400, detail="No text content found in the file")
            
            # Save file to disk
            file_path = self.upload_dir / f"{resume_id}_{file.filename}"
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(file_content)
            
            # Store resume content and metadata
            self.resumes[resume_id] = text_content
            self.resume_info[resume_id] = {
                "resume_id": resume_id,
                "filename": file.filename,
                "upload_time": str(Path(file_path).stat().st_mtime),
                "file_size": len(file_content)
            }
            
            logger.info(f"Resume uploaded successfully: {file.filename} (ID: {resume_id})")
            
            return resume_id
            
        except Exception as e:
            logger.error(f"Error uploading resume: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
    
    def simple_search(self, text: str, query: str) -> str:
        """Simple text search and response generation"""
        query_lower = query.lower()
        text_lower = text.lower()
        
        # Find relevant sentences
        sentences = text.split('.')
        relevant_sentences = []
        
        for sentence in sentences:
            if any(word in sentence.lower() for word in query_lower.split()):
                relevant_sentences.append(sentence.strip())
        
        if not relevant_sentences:
            return "I don't have that information in this resume."
        
        # Simple response generation
        if "experience" in query_lower:
            return f"Based on the resume, here's the relevant experience: {' '.join(relevant_sentences[:3])}"
        elif "education" in query_lower:
            return f"Education information from the resume: {' '.join(relevant_sentences[:2])}"
        elif "skill" in query_lower:
            return f"Skills mentioned in the resume: {' '.join(relevant_sentences[:2])}"
        else:
            return f"Here's what I found in the resume: {' '.join(relevant_sentences[:2])}"
    
    def query_resume(self, question: str, resume_id: Optional[str] = None) -> str:
        """Query the resume and get response"""
        try:
            # If no resume_id provided, use the first available resume
            if not resume_id:
                if not self.resumes:
                    raise HTTPException(status_code=400, detail="No resumes uploaded. Please upload a resume first.")
                resume_id = list(self.resumes.keys())[0]
            
            # Check if resume exists
            if resume_id not in self.resumes:
                raise HTTPException(status_code=404, detail=f"Resume with ID {resume_id} not found")
            
            # Get the resume content
            resume_content = self.resumes[resume_id]
            
            # Generate response using simple search
            response = self.simple_search(resume_content, question)
            
            return response
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error querying resume: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")
    
    def get_resume_list(self) -> List[ResumeInfo]:
        """Get list of uploaded resumes"""
        return [ResumeInfo(**info) for info in self.resume_info.values()]
    
    def delete_resume(self, resume_id: str) -> bool:
        """Delete a resume and its associated data"""
        try:
            if resume_id not in self.resumes:
                return False
            
            # Remove from memory
            del self.resumes[resume_id]
            del self.resume_info[resume_id]
            
            # Delete file from disk
            for file_path in self.upload_dir.glob(f"{resume_id}_*"):
                file_path.unlink()
            
            logger.info(f"Resume deleted: {resume_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting resume: {str(e)}")
            return False

# Initialize the system
try:
    qa_system = SimpleResumeQASystem()
    logger.info("Simple Resume QA System initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Resume QA System: {str(e)}")
    qa_system = None

# FastAPI app
app = FastAPI(
    title="Simple Resume Q&A System",
    description="A simple system that answers questions based on uploaded resume content",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

@app.get("/")
async def root():
    return {"message": "Simple Resume Q&A System is running"}

@app.get("/health")
async def health_check():
    return {
        "status": "healthy", 
        "system_initialized": qa_system is not None,
        "uploaded_resumes": len(qa_system.resumes) if qa_system else 0
    }

@app.post("/upload", response_model=UploadResponse)
async def upload_resume(file: UploadFile = File(...)):
    """
    Upload a resume file (PDF, DOCX, or TXT) for Q&A processing.
    """
    if qa_system is None:
        raise HTTPException(status_code=500, detail="Resume QA System not initialized")
    
    # Validate file type
    allowed_types = ['.pdf', '.docx', '.doc', '.txt']
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_types:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file type. Allowed types: {', '.join(allowed_types)}"
        )
    
    # Check file size (limit to 10MB)
    file_content = await file.read()
    if len(file_content) > 10 * 1024 * 1024:  # 10MB
        raise HTTPException(status_code=400, detail="File too large. Maximum size is 10MB")
    
    # Reset file pointer
    await file.seek(0)
    
    try:
        resume_id = await qa_system.upload_resume(file)
        resume_info = qa_system.resume_info[resume_id]
        
        return UploadResponse(
            message="Resume uploaded and processed successfully",
            resume_id=resume_id,
            filename=resume_info["filename"],
            file_size=resume_info["file_size"]
        )
    
    except Exception as e:
        logger.error(f"Error in upload endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

@app.get("/resumes", response_model=List[ResumeInfo])
async def list_resumes():
    """
    Get list of uploaded resumes.
    """
    if qa_system is None:
        raise HTTPException(status_code=500, detail="Resume QA System not initialized")
    
    return qa_system.get_resume_list()

@app.post("/query", response_model=QueryResponse)
async def query_resume(request: QueryRequest):
    """
    Query a specific resume with a question and get a response based on resume content.
    If no resume_id is provided, queries the first uploaded resume.
    """
    if qa_system is None:
        raise HTTPException(status_code=500, detail="Resume QA System not initialized")
    
    try:
        response = qa_system.query_resume(request.query, request.resume_id)
        
        return QueryResponse(
            query=request.query,
            response=response,
            resume_id=request.resume_id
        )
    
    except Exception as e:
        logger.error(f"Error in query endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.delete("/resumes/{resume_id}")
async def delete_resume(resume_id: str):
    """
    Delete a specific resume and its associated data.
    """
    if qa_system is None:
        raise HTTPException(status_code=500, detail="Resume QA System not initialized")
    
    success = qa_system.delete_resume(resume_id)
    if not success:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    return {"message": f"Resume {resume_id} deleted successfully"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

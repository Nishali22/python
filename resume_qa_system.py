import os
import uuid
import shutil
from typing import List, Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv
from llama_index.core import (
    VectorStoreIndex, 
    SimpleDirectoryReader, 
    Document,
    StorageContext,
    Settings
)
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore
import chromadb
from pydantic import BaseModel
import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import JSONResponse
import logging
import aiofiles
import PyPDF2
from docx import Document as DocxDocument
import io

# Load environment variables (commented out to avoid encoding issues)
# load_dotenv()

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

class ResumeQASystem:
    def __init__(self):
        self.llm = None
        self.embed_model = None
        self.chroma_client = None
        self.vector_store = None
        self.storage_context = None
        self.resume_indices = {}  # Store indices for different resumes
        self.resume_info = {}  # Store resume metadata
        self.upload_dir = Path("uploaded_resumes")
        self.upload_dir.mkdir(exist_ok=True)
        
        self.setup_llm()
        self.setup_vector_store()
    
    def setup_llm(self):
        """Setup the LLM and embedding model"""
        api_key = os.getenv("OPENAI_API_KEY", "your_openai_api_key_here")
        if not api_key or api_key == "your_openai_api_key_here":
            logger.warning("OPENAI_API_KEY not found in environment variables. Please set it to use the system.")
            # For testing purposes, we'll continue without the API key
            api_key = "sk-test-key"
        
        # Configure LLM
        self.llm = OpenAI(
            model="gpt-3.5-turbo",
            temperature=0.1,
            api_key=api_key
        )
        
        # Configure embedding model
        self.embed_model = OpenAIEmbedding(
            model="text-embedding-ada-002",
            api_key=api_key
        )
        
        # Set global settings
        Settings.llm = self.llm
        Settings.embed_model = self.embed_model
        
        logger.info("LLM and embedding model configured successfully")
    
    def setup_vector_store(self):
        """Setup ChromaDB vector store"""
        # Initialize ChromaDB client
        self.chroma_client = chromadb.PersistentClient(path="./chroma_db")
        
        # Create or get collection
        self.chroma_collection = self.chroma_client.get_or_create_collection(
            name="resume_data"
        )
        
        # Create vector store
        self.vector_store = ChromaVectorStore(chroma_collection=self.chroma_collection)
        
        # Create storage context
        self.storage_context = StorageContext.from_defaults(
            vector_store=self.vector_store
        )
        
        logger.info("Vector store configured successfully")
    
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
            
            # Create document
            document = Document(
                text=text_content,
                metadata={
                    "resume_id": resume_id,
                    "filename": file.filename,
                    "file_type": Path(file.filename).suffix.lower()
                }
            )
            
            # Create index for this resume
            index = VectorStoreIndex.from_documents(
                [document],
                storage_context=self.storage_context
            )
            
            # Store index and metadata
            self.resume_indices[resume_id] = index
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
    
    def get_custom_prompt(self) -> str:
        """Get the custom prompt for the query engine"""
        return """
        You are a helpful assistant that answers questions based strictly on the provided resume content.
        
        Instructions:
        1. Answer ONLY based on the information provided in the resume
        2. Do not make up or hallucinate any information not present in the resume
        3. If the question cannot be answered from the resume, say "I don't have that information in my resume"
        4. Be concise but informative
        5. Maintain a professional tone
        6. If asked "Tell me about yourself", provide a comprehensive summary based on the resume
        
        Resume Content:
        {context_str}
        
        Question: {query_str}
        
        Answer:
        """
    
    def query_resume(self, question: str, resume_id: Optional[str] = None) -> str:
        """Query the resume and get response"""
        try:
            # If no resume_id provided, use the first available resume
            if not resume_id:
                if not self.resume_indices:
                    raise HTTPException(status_code=400, detail="No resumes uploaded. Please upload a resume first.")
                resume_id = list(self.resume_indices.keys())[0]
            
            # Check if resume exists
            if resume_id not in self.resume_indices:
                raise HTTPException(status_code=404, detail=f"Resume with ID {resume_id} not found")
            
            # Get the index for this resume
            index = self.resume_indices[resume_id]
            
            # Create query engine with custom prompt
            query_engine = index.as_query_engine(
                llm=self.llm,
                response_mode="compact",
                similarity_top_k=3
            )
            
            # Update the query engine with custom prompt
            query_engine.update_prompts({
                "response_synthesizer:text_qa_template": self.get_custom_prompt()
            })
            
            # Get response
            response = query_engine.query(question)
            
            return str(response)
            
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
            if resume_id not in self.resume_indices:
                return False
            
            # Remove from memory
            del self.resume_indices[resume_id]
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
    qa_system = ResumeQASystem()
    logger.info("Resume QA System with upload functionality initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Resume QA System: {str(e)}")
    qa_system = None

# FastAPI app
app = FastAPI(
    title="Resume Q&A System with Upload",
    description="A system that answers questions based on uploaded resume content using LLMs",
    version="2.0.0"
)

@app.get("/")
async def root():
    return {"message": "Resume Q&A System with Upload is running"}

@app.get("/health")
async def health_check():
    return {
        "status": "healthy", 
        "system_initialized": qa_system is not None,
        "uploaded_resumes": len(qa_system.resume_indices) if qa_system else 0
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

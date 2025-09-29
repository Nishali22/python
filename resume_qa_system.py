import os
from typing import List, Dict, Any
from dotenv import load_dotenv
from llama_index.core import (
    VectorStoreIndex, 
    SimpleDirectoryReader, 
    StorageContext,
    Settings
)
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore
import chromadb
from pydantic import BaseModel
import uvicorn
from fastapi import FastAPI, HTTPException
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    query: str
    response: str

class ResumeQASystem:
    def __init__(self):
        self.index = None
        self.query_engine = None
        self.setup_llm()
        self.setup_vector_store()
        self.load_resume_data()
    
    def setup_llm(self):
        """Setup the LLM and embedding model"""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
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
    
    def load_resume_data(self):
        """Load and index resume data"""
        try:
            # Create a temporary directory with resume data
            if not os.path.exists("./temp_resume"):
                os.makedirs("./temp_resume")
            
            # Copy resume data to temp directory
            with open("resume_data.txt", "r", encoding="utf-8") as f:
                resume_content = f.read()
            
            with open("./temp_resume/resume.txt", "w", encoding="utf-8") as f:
                f.write(resume_content)
            
            # Load documents
            documents = SimpleDirectoryReader("./temp_resume").load_data()
            
            # Create index
            self.index = VectorStoreIndex.from_documents(
                documents, 
                storage_context=self.storage_context
            )
            
            # Create query engine with custom prompt
            self.query_engine = self.index.as_query_engine(
                llm=self.llm,
                response_mode="compact",
                similarity_top_k=3
            )
            
            logger.info("Resume data loaded and indexed successfully")
            
        except Exception as e:
            logger.error(f"Error loading resume data: {str(e)}")
            raise
    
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
    
    def query_resume(self, question: str) -> str:
        """Query the resume and get response"""
        try:
            # Update the query engine with custom prompt
            self.query_engine.update_prompts({
                "response_synthesizer:text_qa_template": self.get_custom_prompt()
            })
            
            # Get response
            response = self.query_engine.query(question)
            
            return str(response)
            
        except Exception as e:
            logger.error(f"Error querying resume: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

# Initialize the system
try:
    qa_system = ResumeQASystem()
    logger.info("Resume QA System initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Resume QA System: {str(e)}")
    qa_system = None

# FastAPI app
app = FastAPI(
    title="Resume Q&A System",
    description="A system that answers questions based on resume content using LLMs",
    version="1.0.0"
)

@app.get("/")
async def root():
    return {"message": "Resume Q&A System is running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "system_initialized": qa_system is not None}

@app.post("/query", response_model=QueryResponse)
async def query_resume(request: QueryRequest):
    """
    Query the resume with a question and get a response based on resume content.
    """
    if qa_system is None:
        raise HTTPException(status_code=500, detail="Resume QA System not initialized")
    
    try:
        response = qa_system.query_resume(request.query)
        
        return QueryResponse(
            query=request.query,
            response=response
        )
    
    except Exception as e:
        logger.error(f"Error in query endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

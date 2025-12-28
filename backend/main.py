"""
FastAPI Backend for RAG Application

Endpoints:
- POST /upload: Upload and process documents
- POST /query: Ask questions about uploaded documents
- GET /health: Health check
- POST /clear: Clear all uploaded documents
"""

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
import tempfile
from rag import RAGSystem

# Initialize FastAPI app
app = FastAPI(title="RAG Chat API", version="1.0.0")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8001", "http://localhost:3000", "http://localhost:5173", "*"],  # Frontend servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global RAG system instance (in-memory, no persistence)
# NO LLM REQUIRED - Uses retrieval-only approach with HuggingFace embeddings
# Returns the most relevant document chunks based on semantic similarity
rag_system = RAGSystem(
    num_chunks=3  # Number of most relevant chunks to retrieve (can be adjusted)
)


# Request/Response models
class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    source_documents: list


class UploadResponse(BaseModel):
    message: str
    filename: str


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "message": "RAG API is running"}


@app.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload and process a document (PDF or TXT).
    
    The document is:
    1. Saved temporarily
    2. Processed and chunked
    3. Embedded and stored in FAISS (in-memory)
    4. Temporary file is deleted
    """
    # Validate file type
    file_type = file.filename.split('.')[-1].lower()
    if file_type not in ['pdf', 'txt']:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported"
        )
    
    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_type}") as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_file_path = tmp_file.name
    
    try:
        # Process document through RAG system
        rag_system.process_documents(tmp_file_path, file_type)
        
        return UploadResponse(
            message="Document uploaded and processed successfully",
            filename=file.filename
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing document: {str(e)}"
        )
    finally:
        # Clean up temporary file
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)


@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Query the RAG system with a question.
    
    The system will:
    1. Convert question to embedding
    2. Search for most semantically similar chunks in uploaded documents
    3. Return the retrieved chunks as the answer (NO LLM generation)
    """
    if not request.question or not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )
    
    try:
        # Query RAG system
        result = rag_system.query(request.question)
        
        return QueryResponse(
            answer=result["answer"],
            source_documents=result["source_documents"]
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )


@app.post("/clear")
async def clear_documents():
    """Clear all uploaded documents from memory."""
    rag_system.clear_documents()
    return {"message": "All documents cleared successfully"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


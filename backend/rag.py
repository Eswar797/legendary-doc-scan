"""
RAG (Retrieval-Augmented Generation) Module - Retrieval Only (No LLM)

This module handles:
- Document loading and processing
- Text chunking
- Embedding generation
- Vector store management (FAISS in-memory)
- Retrieval of relevant document chunks (NO LLM generation)

Note: This is a retrieval-only system. It returns the most relevant document chunks
based on semantic similarity, without using an LLM to generate answers.
"""

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.vectorstores import FAISS
from langchain.document_loaders import PyPDFLoader, TextLoader
from typing import List, Optional
import os
import tempfile

# Import embeddings - using HuggingFace (no API key needed)
try:
    from langchain_community.embeddings import HuggingFaceEmbeddings
except ImportError:
    # Fallback for older LangChain versions
    try:
        from langchain.embeddings import HuggingFaceEmbeddings
    except ImportError:
        raise ImportError("Please install langchain-community: pip install langchain-community")


class RAGSystem:
    """
    RAG System for document-based retrieval (NO LLM).
    Uses FAISS as in-memory vector store (no persistence).
    
    This system performs semantic search to find the most relevant document chunks
    based on the user's question, but does NOT generate answers using an LLM.
    Instead, it returns the retrieved chunks as the answer.
    """
    
    def __init__(self, num_chunks: int = 3):
        """
        Initialize RAG System (retrieval-only, no LLM).
        
        Args:
            num_chunks: Number of most relevant chunks to retrieve (default: 3)
        """
        self.num_chunks = num_chunks
        
        # Initialize embeddings using HuggingFace (open-source, no API key needed)
        # This downloads the model on first use (~80MB)
        print("Loading HuggingFace embeddings (this may take a moment on first run)...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        print("Embeddings loaded successfully!")
        
        # Text splitter for chunking documents
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,  # Characters per chunk
            chunk_overlap=200,  # Overlap between chunks
            length_function=len,
        )
        
        # Vector store (in-memory, no persistence)
        self.vector_store: Optional[FAISS] = None
        self.retriever = None
    
    def load_document(self, file_path: str, file_type: str) -> List:
        """
        Load document based on file type.
        
        Args:
            file_path: Path to the document file
            file_type: Type of file ('pdf' or 'txt')
        
        Returns:
            List of Document objects
        """
        if file_type.lower() == 'pdf':
            loader = PyPDFLoader(file_path)
        elif file_type.lower() == 'txt':
            loader = TextLoader(file_path, encoding='utf-8')
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
        
        documents = loader.load()
        return documents
    
    def process_documents(self, file_path: str, file_type: str) -> None:
        """
        Process uploaded documents:
        1. Load document
        2. Split into chunks
        3. Generate embeddings
        4. Store in FAISS vector store
        
        Args:
            file_path: Path to the document file
            file_type: Type of file ('pdf' or 'txt')
        """
        # Load document
        documents = self.load_document(file_path, file_type)
        
        # Split into chunks
        chunks = self.text_splitter.split_documents(documents)
        
        # Generate embeddings and store in FAISS
        if self.vector_store is None:
            # Create new vector store
            self.vector_store = FAISS.from_documents(chunks, self.embeddings)
        else:
            # Add to existing vector store
            self.vector_store.add_documents(chunks)
        
        # Create retriever (no LLM chain needed)
        self.retriever = self.vector_store.as_retriever(
            search_kwargs={"k": self.num_chunks}  # Retrieve top N relevant chunks
        )
    
    def query(self, question: str) -> dict:
        """
        Query the RAG system with a question (retrieval-only, no LLM generation).
        
        This method:
        1. Converts the question to an embedding
        2. Searches for the most semantically similar document chunks
        3. Returns those chunks as the answer (no LLM generation)
        
        Args:
            question: User's question
        
        Returns:
            Dictionary with 'answer' (formatted retrieved chunks) and 'source_documents'
        """
        if self.retriever is None or self.vector_store is None:
            return {
                "answer": "No documents uploaded yet. Please upload a document first.",
                "source_documents": []
            }
        
        # Retrieve relevant document chunks based on semantic similarity
        relevant_docs = self.retriever.get_relevant_documents(question)
        
        if not relevant_docs or len(relevant_docs) == 0:
            return {
                "answer": "Answer not available in the document",
                "source_documents": []
            }
        
        # Format retrieved chunks as the answer
        # Combine all relevant chunks into a readable format
        answer_parts = []
        for i, doc in enumerate(relevant_docs, 1):
            answer_parts.append(f"[Relevant Information {i}]\n{doc.page_content}")
        
        answer = "\n\n".join(answer_parts)
        
        # Prepare source documents metadata
        source_documents = [
            {
                "content": doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content,
                "metadata": doc.metadata,
                "relevance_score": "High"  # FAISS similarity search returns most relevant
            }
            for doc in relevant_docs
        ]
        
        return {
            "answer": answer,
            "source_documents": source_documents
        }
    
    def clear_documents(self) -> None:
        """Clear all documents from the vector store."""
        self.vector_store = None
        self.retriever = None

"""RAG Orchestrator Service - Main API endpoints."""
import asyncio
import logging
import sys
from pathlib import Path

# Add shared module to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional

from rag_service import RAGService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Request timeout for the entire endpoint
REQUEST_TIMEOUT = 55.0  # seconds

app = FastAPI(
    title="RAG Orchestrator Service",
    description="Query documents using RAG (Retrieval-Augmented Generation)",
    version="1.0.0",
)


@app.exception_handler(asyncio.TimeoutError)
async def timeout_exception_handler(request: Request, exc: asyncio.TimeoutError):
    """Handle timeout errors gracefully."""
    logger.error(f"Request timeout for {request.url.path}")
    return JSONResponse(
        status_code=504,
        content={"detail": "Request timed out. Please try again with a simpler query."}
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize service
rag_service = RAGService()


# Request/Response Models
class QueryRequest(BaseModel):
    """Request model for document queries."""
    question: str = Field(..., min_length=1, description="The question to ask")
    max_context_chunks: Optional[int] = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum number of context chunks to use"
    )


class SourceInfo(BaseModel):
    """Source document information."""
    filename: str
    document_id: str
    chunk_index: int
    similarity_score: float
    preview: str


class QueryResponse(BaseModel):
    """Response model for document queries."""
    answer: str
    sources: List[SourceInfo]
    query: str


class DocumentInfo(BaseModel):
    """Document information."""
    document_id: str
    filename: str
    chunks: int


class DocumentListResponse(BaseModel):
    """Response model for document listing."""
    documents: List[DocumentInfo]


class HealthResponse(BaseModel):
    """Health check response."""
    status: str


# API Endpoints
@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest) -> QueryResponse:
    """
    Query documents and get AI-generated response.

    Uses RAG to find relevant document chunks and generate
    a comprehensive answer using Claude.
    """
    try:
        # Wrap the entire query in a timeout
        result = await asyncio.wait_for(
            rag_service.query(
                question=request.question,
                max_chunks=request.max_context_chunks or 5
            ),
            timeout=REQUEST_TIMEOUT
        )

        return QueryResponse(
            answer=result["answer"],
            sources=[SourceInfo(**source) for source in result["sources"]],
            query=request.question
        )
    except asyncio.TimeoutError:
        logger.error(f"Query timed out: {request.question[:50]}...")
        raise HTTPException(
            status_code=504,
            detail="Request timed out. Please try a simpler question."
        )
    except Exception as e:
        logger.error(f"Query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint for service monitoring."""
    return HealthResponse(status="healthy")


@app.get("/documents", response_model=DocumentListResponse)
async def list_documents() -> DocumentListResponse:
    """List all available documents in the system."""
    try:
        documents = await rag_service.list_documents()
        return DocumentListResponse(
            documents=[DocumentInfo(**doc) for doc in documents]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

"""Document Ingestion Service - Main API endpoints."""
import sys
import os
import uuid
from pathlib import Path
from enum import Enum
from typing import Optional

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# Add shared module to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from document_processor import DocumentProcessor
from vector_store import VectorStore


app = FastAPI(
    title="Document Ingestion Service",
    description="Upload and process documents for RAG system",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# Processing state manager (encapsulated instead of global)
class ProcessingStage(str, Enum):
    """Processing stages for document ingestion."""
    IDLE = "idle"
    READING = "reading"
    EXTRACTING = "extracting_text"
    EMBEDDING = "embedding"
    STORING = "storing"
    COMPLETE = "complete"
    ERROR = "error"


class ProcessingStateManager:
    """Manages the processing state for document ingestion."""

    def __init__(self):
        self._reset()

    def _reset(self):
        """Reset state to initial values."""
        self._is_processing = False
        self._current_file = ""
        self._stage = ProcessingStage.IDLE
        self._progress = 0
        self._total_chunks = 0
        self._processed_chunks = 0

    def start(self, filename: str):
        """Start processing a new file."""
        self._is_processing = True
        self._current_file = filename
        self._stage = ProcessingStage.READING
        self._progress = 10

    def update(
        self,
        stage: ProcessingStage,
        progress: int,
        total_chunks: int = 0,
        processed_chunks: int = 0
    ):
        """Update processing state."""
        self._stage = stage
        self._progress = progress
        if total_chunks:
            self._total_chunks = total_chunks
        if processed_chunks:
            self._processed_chunks = processed_chunks

    def complete(self, chunks_count: int):
        """Mark processing as complete."""
        self._stage = ProcessingStage.COMPLETE
        self._progress = 100
        self._processed_chunks = chunks_count
        self._is_processing = False

    def error(self):
        """Mark processing as failed."""
        self._stage = ProcessingStage.ERROR
        self._is_processing = False

    def reset(self):
        """Reset state."""
        self._reset()

    def get_status(self) -> dict:
        """Get current processing status."""
        return {
            "is_processing": self._is_processing,
            "current_file": self._current_file,
            "stage": self._stage.value,
            "progress": self._progress,
            "total_chunks": self._total_chunks,
            "processed_chunks": self._processed_chunks
        }


# Initialize services
document_processor = DocumentProcessor()
vector_store = VectorStore()
processing_state = ProcessingStateManager()


# Response Models
class IngestResponse(BaseModel):
    """Response model for document ingestion."""
    status: str
    document_id: str
    filename: str
    chunks_created: int


class DocumentInfo(BaseModel):
    """Document information."""
    document_id: str
    filename: str
    chunks: int


class DocumentListResponse(BaseModel):
    """Response model for document listing."""
    documents: list[DocumentInfo]


class HealthResponse(BaseModel):
    """Health check response."""
    status: str


class ProcessingStatusResponse(BaseModel):
    """Response model for processing status."""
    is_processing: bool
    current_file: str
    stage: str
    progress: int
    total_chunks: int
    processed_chunks: int


# API Endpoints
@app.post("/ingest", response_model=IngestResponse)
async def ingest_document(file: UploadFile = File(...)) -> IngestResponse:
    """
    Ingest a document into the vector database.

    Processes the uploaded file, extracts text, creates chunks,
    generates embeddings, and stores in the vector database.
    """
    try:
        processing_state.start(file.filename)

        # Read file content
        content = await file.read()
        file_extension = os.path.splitext(file.filename)[1].lower()

        # Extract text and create chunks
        processing_state.update(ProcessingStage.EXTRACTING, 20)
        chunks = document_processor.process_document(
            content, file_extension, file.filename
        )

        # Store chunks with embeddings
        processing_state.update(
            ProcessingStage.EMBEDDING,
            40,
            total_chunks=len(chunks)
        )

        document_id = str(uuid.uuid4())
        await vector_store.store_chunks(chunks, document_id, file.filename)

        # Mark complete
        processing_state.complete(len(chunks))

        return IngestResponse(
            status="success",
            document_id=document_id,
            filename=file.filename,
            chunks_created=len(chunks)
        )

    except Exception as e:
        processing_state.error()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint for service monitoring."""
    return HealthResponse(status="healthy")


@app.get("/documents", response_model=DocumentListResponse)
async def list_documents() -> DocumentListResponse:
    """List all ingested documents."""
    try:
        documents = await vector_store.list_documents()
        return DocumentListResponse(
            documents=[DocumentInfo(**doc) for doc in documents]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/processing-status", response_model=ProcessingStatusResponse)
async def get_processing_status() -> ProcessingStatusResponse:
    """Get current processing status for real-time updates."""
    return ProcessingStatusResponse(**processing_state.get_status())


class DeleteResponse(BaseModel):
    """Response model for document deletion."""
    status: str
    document_id: str
    chunks_deleted: int
    message: str


@app.delete("/documents/{document_id}", response_model=DeleteResponse)
async def delete_document(document_id: str) -> DeleteResponse:
    """
    Delete a document and all its chunks from the vector database.

    Args:
        document_id: The unique identifier of the document to delete

    Returns:
        DeleteResponse with deletion details
    """
    try:
        chunks_deleted = await vector_store.delete_document(document_id)

        if chunks_deleted == 0:
            raise HTTPException(
                status_code=404,
                detail=f"Document {document_id} not found"
            )

        return DeleteResponse(
            status="success",
            document_id=document_id,
            chunks_deleted=chunks_deleted,
            message=f"Successfully deleted document and {chunks_deleted} chunks"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/pdfs/{filename}")
async def serve_pdf(filename: str):
    """
    Serve a PDF file from the docs directories.

    Searches in priority order:
    1. comprehensive-plan/
    2. city-docs/
    3. other/

    Args:
        filename: Name of the PDF file to serve

    Returns:
        FileResponse with the PDF
    """
    # Sanitize filename to prevent directory traversal
    safe_filename = os.path.basename(filename)

    # Check it's actually a PDF
    if not safe_filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files can be served")

    # Determine base docs directory (Docker vs local)
    if os.path.exists("/docs"):
        docs_base = Path("/docs")
    else:
        docs_base = Path(__file__).parent.parent / "docs"

    # Search directories in priority order
    search_dirs = ["comprehensive-plan", "city-docs", "other"]

    for subdir in search_dirs:
        pdf_path = docs_base / subdir / safe_filename
        if pdf_path.exists() and pdf_path.is_file():
            # Return PDF for inline display (no filename= param which triggers download)
            return FileResponse(
                path=pdf_path,
                media_type="application/pdf",
                headers={"Content-Disposition": f"inline; filename=\"{safe_filename}\""}
            )

    # Not found in any directory
    raise HTTPException(
        status_code=404,
        detail=f"PDF file {safe_filename} not found in any docs directory"
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

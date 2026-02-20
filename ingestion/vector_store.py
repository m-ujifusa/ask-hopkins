"""Vector Store - Handles vector database operations using OpenAI embeddings."""
import logging
import os
import uuid
from dataclasses import dataclass
from typing import Dict, List

from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.http import models

# Import shared config
try:
    from shared import qdrant_config
except ImportError:
    @dataclass
    class QdrantConfigFallback:
        host: str = os.getenv("QDRANT_HOST", "qdrant-service")
        port: int = int(os.getenv("QDRANT_PORT", "6333"))
        collection_name: str = "city_documents"

    qdrant_config = QdrantConfigFallback()

logger = logging.getLogger(__name__)

# OpenAI embedding model
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSION = 1536


class VectorStore:
    """Handles storing and retrieving document embeddings using OpenAI."""

    def __init__(self):
        """Initialize vector store with Qdrant and OpenAI connections."""
        self._client = QdrantClient(
            host=qdrant_config.host,
            port=qdrant_config.port
        )
        self._collection_name = qdrant_config.collection_name
        self._openai = OpenAI()
        self._ensure_collection_exists()
        logger.info("VectorStore initialized with OpenAI embeddings")

    def _get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Get embeddings for multiple texts using OpenAI API."""
        response = self._openai.embeddings.create(
            model=OPENAI_EMBEDDING_MODEL,
            input=texts
        )
        return [item.embedding for item in response.data]

    def _ensure_collection_exists(self) -> None:
        """Create collection if it doesn't exist."""
        try:
            collections = self._client.get_collections().collections
            collection_exists = any(
                col.name == self._collection_name for col in collections
            )

            if not collection_exists:
                self._client.create_collection(
                    collection_name=self._collection_name,
                    vectors_config=models.VectorParams(
                        size=EMBEDDING_DIMENSION,
                        distance=models.Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self._collection_name}")

        except Exception as e:
            logger.error(f"Error ensuring collection exists: {e}")

    async def store_chunks(
        self,
        chunks: List[Dict],
        document_id: str,
        filename: str
    ) -> None:
        """Store document chunks in vector database."""
        if not chunks:
            return

        # Process in batches to avoid OpenAI token limits
        # Reduced to 20 chunks to handle larger documents safely
        BATCH_SIZE = 20
        total_stored = 0

        for i in range(0, len(chunks), BATCH_SIZE):
            batch_chunks = chunks[i:i + BATCH_SIZE]
            texts = [chunk["text"] for chunk in batch_chunks]

            # Generate embeddings via OpenAI (batch)
            embeddings = self._get_embeddings(texts)

            # Create points with correct global index
            points = []
            for j, (chunk, embedding) in enumerate(zip(batch_chunks, embeddings)):
                point_id = str(uuid.uuid4())
                metadata = chunk.get("metadata", {})
                point = models.PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "text": chunk["text"],
                        "document_id": document_id,
                        "filename": filename,
                        "chunk_index": i + j,
                        **metadata
                    }
                )
                points.append(point)

            # Upload batch to Qdrant
            self._client.upsert(
                collection_name=self._collection_name,
                points=points
            )
            total_stored += len(points)
            logger.info(f"Stored batch {i // BATCH_SIZE + 1}: {len(points)} chunks")

        logger.info(
            f"Stored {total_stored} total chunks for document {filename} "
            f"(ID: {document_id[:8]}...)"
        )

    def _create_points(
        self,
        chunks: List[Dict],
        embeddings: List[List[float]],
        document_id: str,
        filename: str
    ) -> List[models.PointStruct]:
        """Create Qdrant point structures from chunks and embeddings."""
        points = []

        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = str(uuid.uuid4())
            metadata = chunk.get("metadata", {})

            point = models.PointStruct(
                id=point_id,
                vector=embedding,
                payload={
                    "text": chunk["text"],
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": i,
                    **metadata
                }
            )
            points.append(point)

        return points

    async def search(self, query: str, limit: int = 5) -> List[Dict]:
        """Search for similar chunks."""
        embeddings = self._get_embeddings([query])
        query_embedding = embeddings[0]

        search_result = self._client.search(
            collection_name=self._collection_name,
            query_vector=query_embedding,
            limit=limit
        )

        results = []
        for hit in search_result:
            results.append({
                "text": hit.payload["text"],
                "score": hit.score,
                "metadata": {
                    "filename": hit.payload["filename"],
                    "document_id": hit.payload["document_id"],
                    "chunk_index": hit.payload["chunk_index"]
                }
            })

        return results

    async def list_documents(self) -> List[Dict]:
        """List all documents in the collection."""
        try:
            scroll_result = self._client.scroll(
                collection_name=self._collection_name,
                limit=1000
            )

            documents = {}
            for point in scroll_result[0]:
                doc_id = point.payload["document_id"]
                if doc_id not in documents:
                    documents[doc_id] = {
                        "document_id": doc_id,
                        "filename": point.payload["filename"],
                        "chunks": 0
                    }
                documents[doc_id]["chunks"] += 1

            return list(documents.values())

        except Exception as e:
            logger.error(f"Error listing documents: {e}")
            return []

    async def delete_document(self, document_id: str) -> int:
        """Delete all chunks for a specific document."""
        try:
            scroll_result = self._client.scroll(
                collection_name=self._collection_name,
                scroll_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(value=document_id)
                        )
                    ]
                ),
                limit=10000
            )

            points = scroll_result[0]
            point_ids = [point.id for point in points]

            if not point_ids:
                logger.warning(f"No chunks found for document {document_id}")
                return 0

            self._client.delete(
                collection_name=self._collection_name,
                points_selector=models.PointIdsList(points=point_ids)
            )

            logger.info(f"Deleted {len(point_ids)} chunks for document {document_id}")
            return len(point_ids)

        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {e}")
            raise

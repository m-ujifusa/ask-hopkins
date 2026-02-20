"""Vector Client - Handles vector database operations using OpenAI embeddings."""
import asyncio
import logging
import os
from dataclasses import dataclass
from functools import partial
from typing import Dict, List

import httpx
from openai import AsyncOpenAI
from qdrant_client import QdrantClient

# Timeout configuration
EMBEDDING_TIMEOUT = 15.0  # seconds for embedding API calls

# Import shared config
try:
    from shared import qdrant_config, search_config
except ImportError:
    @dataclass
    class QdrantConfigFallback:
        host: str = os.getenv("QDRANT_HOST", "qdrant-service")
        port: int = int(os.getenv("QDRANT_PORT", "6333"))
        collection_name: str = "city_documents"

    @dataclass
    class SearchConfigFallback:
        default_limit: int = 5
        min_similarity_score: float = 0.3

    qdrant_config = QdrantConfigFallback()
    search_config = SearchConfigFallback()

logger = logging.getLogger(__name__)

# OpenAI embedding model - text-embedding-3-small is fast and cheap
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSION = 1536


class VectorClient:
    """Client for vector database operations using OpenAI embeddings."""

    def __init__(self):
        """Initialize the vector client with Qdrant connection and OpenAI client."""
        self._client = QdrantClient(
            host=qdrant_config.host,
            port=qdrant_config.port,
            timeout=10.0  # Connection timeout for Qdrant
        )
        self._collection_name = qdrant_config.collection_name
        # Use async OpenAI client with timeout
        self._openai = AsyncOpenAI(
            timeout=httpx.Timeout(EMBEDDING_TIMEOUT, connect=5.0)
        )
        logger.info("VectorClient initialized with async OpenAI embeddings")

    async def _get_embedding(self, text: str) -> List[float]:
        """Get embedding for a single text using OpenAI API (async)."""
        try:
            response = await asyncio.wait_for(
                self._openai.embeddings.create(
                    model=OPENAI_EMBEDDING_MODEL,
                    input=text
                ),
                timeout=EMBEDDING_TIMEOUT
            )
            return response.data[0].embedding
        except asyncio.TimeoutError:
            logger.error("OpenAI embedding request timed out")
            raise
        except Exception as e:
            logger.error(f"Error getting embedding: {e}")
            raise

    async def search(
        self,
        query: str,
        limit: int = 5,
        min_score: float = None
    ) -> List[Dict]:
        """
        Search for similar documents using OpenAI embeddings (async).

        Args:
            query: User's search query
            limit: Number of results to return
            min_score: Minimum similarity threshold

        Returns:
            List of search results with text, score, and metadata
        """
        if min_score is None:
            min_score = search_config.min_similarity_score

        try:
            # Get query embedding from OpenAI (async)
            query_embedding = await self._get_embedding(query)

            # Run Qdrant search in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            search_result = await loop.run_in_executor(
                None,
                partial(
                    self._client.search,
                    collection_name=self._collection_name,
                    query_vector=query_embedding,
                    limit=limit,
                    score_threshold=min_score
                )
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

        except asyncio.TimeoutError:
            logger.error("Vector search timed out")
            return []
        except Exception as e:
            logger.error(f"Error searching vector database: {e}")
            return []

    async def list_documents(self) -> List[Dict]:
        """List all documents in the collection (async)."""
        try:
            # Run Qdrant scroll in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            scroll_result = await loop.run_in_executor(
                None,
                partial(
                    self._client.scroll,
                    collection_name=self._collection_name,
                    limit=1000
                )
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

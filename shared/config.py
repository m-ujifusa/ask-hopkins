"""Shared configuration for backend services."""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class QdrantConfig:
    """Qdrant vector database configuration."""
    host: str = os.getenv("QDRANT_HOST", "qdrant-service")
    port: int = int(os.getenv("QDRANT_PORT", "6333"))
    collection_name: str = "city_documents"


@dataclass(frozen=True)
class EmbeddingConfig:
    """Embedding model configuration."""
    model_name: str = "BAAI/bge-large-en-v1.5"
    vector_size: int = 1024
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-12-v2"


@dataclass(frozen=True)
class ChunkingConfig:
    """Document chunking configuration.

    Optimized defaults for RAG retrieval:
    - 1000 chars is roughly 150-200 words, good for focused retrieval
    - 200 char overlap preserves context across chunk boundaries
    - 200 char minimum filters out noise without losing content
    """
    chunk_size: int = 1000      # Target chunk size (reduced for better retrieval)
    chunk_overlap: int = 200    # Overlap between chunks
    min_chunk_length: int = 200 # Minimum viable chunk size


@dataclass(frozen=True)
class SearchConfig:
    """Search and retrieval configuration."""
    default_limit: int = 5
    initial_limit_multiplier: int = 4
    max_initial_results: int = 20
    min_similarity_score: float = 0.5
    vector_score_weight: float = 0.3
    rerank_score_weight: float = 0.7


@dataclass(frozen=True)
class LLMConfig:
    """LLM configuration."""
    model: str = "claude-3-haiku-20240307"
    max_tokens: int = 2500
    temperature: float = 0.3
    api_key: Optional[str] = os.getenv("ANTHROPIC_API_KEY")


# Singleton instances
qdrant_config = QdrantConfig()
embedding_config = EmbeddingConfig()
chunking_config = ChunkingConfig()
search_config = SearchConfig()
llm_config = LLMConfig()

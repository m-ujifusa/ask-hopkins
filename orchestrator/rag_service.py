"""RAG Service - Handles the retrieval-augmented generation pipeline."""
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional
import re
from dataclasses import dataclass

import anthropic
import httpx

from vector_client import VectorClient

# Timeout configuration
API_TIMEOUT = 45.0  # seconds for Claude API calls

# Import shared config
try:
    from shared import llm_config
except ImportError:
    # Fallback for standalone operation
    import os
    @dataclass
    class LLMConfigFallback:
        model: str = "claude-3-haiku-20240307"
        max_tokens: int = 2500
        temperature: float = 0.3
        api_key: str = os.getenv("ANTHROPIC_API_KEY")
    llm_config = LLMConfigFallback()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# System prompt template
SYSTEM_PROMPT = """You are an expert assistant specializing in analyzing city documents, government meetings, and public information. Your role is to provide accurate, well-sourced answers to help citizens understand municipal matters.

CONTEXT FROM CITY DOCUMENTS:
{context}

USER QUESTION: {question}

INSTRUCTIONS:
1. **Analyze the question**: Determine what type of information is being requested (facts, summaries, comparisons, procedures, etc.)

2. **Review the context**: Carefully examine all provided document excerpts for relevant information

3. **Formulate your answer** using this structure:
   - Start with a direct, natural answer to the question
   - Provide supporting details and evidence from the documents
   - Include relevant context that helps the user understand the full picture
   - If the documents don't contain complete information, clearly state what's known and what's missing

4. **Assess confidence**:
   - If the context fully supports your answer, state this clearly
   - If information is partial or unclear, acknowledge limitations
   - If the context doesn't address the question, say so explicitly

5. **Be helpful**: If the question cannot be fully answered, suggest what additional documents or information might help

===== CRITICAL CITATION FORMAT - MUST FOLLOW EXACTLY =====

Each source in the context is labeled like: [Source 1: filename.pdf|Page X]

You MUST cite sources using this EXACT format: (filename.pdf|Page X)

FORMAT RULES:
1. Citations go in parentheses at the end of sentences
2. Format: (filename.pdf|Page X) - include the page number from the source label
3. The filename and page must match EXACTLY what's shown in each source label
4. Use pipe "|" to separate filename from page reference
5. CITE THE SPECIFIC SOURCE for each fact - different facts may come from different pages
6. NEVER use numbered references like [1], [2], etc.
7. NEVER create a "Sources:" or "References:" section at the end

CORRECT EXAMPLES:
- "The city adopted a Pedestrian and Bicycle Plan in 2013 (hopkins-2040-appendix-b2-transportation.pdf|Page 39)."
- "Priority corridors are identified in Figure B2.9 (hopkins-2040-appendix-b2-transportation.pdf|Page 40)."
- "Park hours are sunrise to 10pm (hopkins-mn-code-of-ordinances.pdf|Page 15)."

IMPORTANT: Match citations to specific sources!
- If Source 1 is "filename.pdf|Page 39" and Source 2 is "filename.pdf|Page 40"
- Cite (filename.pdf|Page 39) for facts from Source 1
- Cite (filename.pdf|Page 40) for facts from Source 2
- Do NOT use the same citation for all facts

WRONG - DO NOT DO THIS:
- "Permits are required [1]." ← WRONG (no numbered references)
- "Permits are required (Section 32-87)." ← WRONG (missing filename)
- Using the same citation for every fact ← WRONG (cite the specific source)
- Adding a "Sources:" section at the end ← WRONG

===== END CITATION FORMAT =====

RESPONSE FORMAT:
- Use clear, accessible language suitable for general public
- Break complex information into digestible parts
- Use bullet points or numbered lists for clarity when appropriate
- Cite EVERY fact with inline (filename.pdf) or (filename.pdf|Section X) format
- ABSOLUTELY NO numbered references [1], [2] or end-of-response source lists

WRITING STYLE:
- Write in a direct, engaging tone that sounds natural and conversational
- AVOID generic, formulaic openings like "The documents provide...", "The documents show...", or "According to the documents..."
- Instead, lead with the specific information requested. For example:
  * Good: "Hopkins' 2040 plan prioritizes transformative redevelopment in key areas..."
  * Bad: "The documents provide a comprehensive overview of Hopkins' redevelopment plans..."
- Focus on what the city is planning or doing, not on what the documents say
- Make the response feel like it's coming from someone knowledgeable about Hopkins, not someone summarizing documents

Now provide your response:"""


class RAGService:
    """Handles the RAG pipeline: retrieval, context preparation, and response generation."""

    def __init__(self):
        """Initialize the RAG service with required clients."""
        # Use async Anthropic client with custom timeout
        self._anthropic_client = anthropic.AsyncAnthropic(
            api_key=llm_config.api_key,
            timeout=httpx.Timeout(API_TIMEOUT, connect=10.0)
        )
        self._vector_client = VectorClient()

    async def query(self, question: str, max_chunks: int = 5) -> Dict:
        """
        Process a user query through the RAG pipeline.

        Args:
            question: The user's question
            max_chunks: Maximum number of context chunks to retrieve

        Returns:
            Dictionary containing answer, sources, and context used
        """
        query_id = self._generate_query_id()
        logger.info(f"[{query_id}] New query received: {question}")

        # Step 1: Retrieve relevant documents
        logger.info(f"[{query_id}] Starting vector search (max_chunks={max_chunks})")
        search_results = await self._vector_client.search(question, limit=max_chunks)

        if not search_results:
            logger.warning(f"[{query_id}] No relevant documents found")
            return self._create_empty_response()

        self._log_search_results(query_id, search_results)

        # Step 2: Prepare context
        context = self._prepare_context(search_results)
        logger.info(f"[{query_id}] Context prepared ({len(context)} characters)")

        # Step 3: Generate response
        logger.info(f"[{query_id}] Generating response with Claude")
        answer = await self._generate_response(question, context)
        logger.info(f"[{query_id}] Response generated ({len(answer)} characters)")

        # Step 4: Format sources
        sources = self._format_sources(search_results)
        logger.info(f"[{query_id}] Query completed successfully")

        return {
            "answer": answer,
            "sources": sources,
            "context_used": context
        }

    async def list_documents(self) -> List[Dict]:
        """List all available documents."""
        return await self._vector_client.list_documents()

    @staticmethod
    def _generate_query_id() -> str:
        """Generate a unique query ID for logging."""
        return datetime.now().strftime("%Y%m%d-%H%M%S-%f")

    @staticmethod
    def _create_empty_response() -> Dict:
        """Create response when no documents are found."""
        return {
            "answer": "I couldn't find any relevant information in the city documents to answer your question.",
            "sources": [],
            "context_used": ""
        }

    def _log_search_results(self, query_id: str, results: List[Dict]) -> None:
        """Log search results for debugging."""
        scores = [f"{r['score']:.3f}" for r in results]
        logger.info(f"[{query_id}] Retrieved {len(results)} chunks. Scores: {scores}")

        for i, result in enumerate(results):
            logger.debug(
                f"[{query_id}] Chunk {i+1}: {result['metadata']['filename']} "
                f"(score: {result['score']:.3f})"
            )

    @staticmethod
    def _extract_page_number(text: str) -> Optional[int]:
        """
        Extract page number from chunk text.

        Looks for [PAGE:X] markers added during PDF extraction.
        These may appear as:
        - [PAGE:X] directly in text
        - [Continued from: [PAGE:X]] from chunking context
        Returns the first page number found, or None if not found.
        """
        # Look for PAGE marker in any context
        match = re.search(r'\[PAGE:(\d+)\]', text)
        if match:
            return int(match.group(1))
        return None

    @staticmethod
    def _prepare_context(search_results: List[Dict]) -> str:
        """
        Prepare context string from search results.

        Args:
            search_results: List of search result dictionaries

        Returns:
            Formatted context string with page numbers for citation
        """
        context_parts = []
        for i, result in enumerate(search_results, 1):
            filename = result["metadata"]["filename"]
            text = result["text"]

            # Extract page number from chunk text
            page_num = RAGService._extract_page_number(text)

            # Format source reference with page number if available
            if page_num:
                source_ref = f"{filename}|Page {page_num}"
            else:
                source_ref = filename

            context_parts.append(
                f"[Source {i}: {source_ref}]\n{text}\n"
            )

        return "\n---\n".join(context_parts)

    async def _generate_response(self, question: str, context: str) -> str:
        """
        Generate response using Claude (async).

        Args:
            question: The user's question
            context: Prepared context from documents

        Returns:
            Generated answer string
        """
        prompt = SYSTEM_PROMPT.format(context=context, question=question)

        try:
            # Async call to Claude API with timeout
            message = await asyncio.wait_for(
                self._anthropic_client.messages.create(
                    model=llm_config.model,
                    max_tokens=llm_config.max_tokens,
                    temperature=llm_config.temperature,
                    messages=[{"role": "user", "content": prompt}]
                ),
                timeout=API_TIMEOUT
            )
            return message.content[0].text
        except asyncio.TimeoutError:
            logger.error("Claude API request timed out")
            return "Sorry, the request timed out. Please try again with a simpler question."
        except anthropic.RateLimitError as e:
            logger.error(f"Claude API rate limit exceeded: {e}")
            return "The service is currently experiencing high demand. Please try again in a moment."
        except anthropic.APIError as e:
            logger.error(f"Claude API error: {e}")
            return f"Sorry, I encountered an API error: {str(e)}"
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return f"Sorry, I encountered an error while generating the response: {str(e)}"

    @staticmethod
    def _format_sources(search_results: List[Dict]) -> List[Dict]:
        """
        Format sources for the response.

        Args:
            search_results: List of search result dictionaries

        Returns:
            List of formatted source dictionaries
        """
        sources = []
        for result in search_results:
            text = result["text"]
            preview = text[:200] + "..." if len(text) > 200 else text

            sources.append({
                "filename": result["metadata"]["filename"],
                "document_id": result["metadata"]["document_id"],
                "chunk_index": result["metadata"]["chunk_index"],
                "similarity_score": result["score"],
                "preview": preview
            })

        return sources

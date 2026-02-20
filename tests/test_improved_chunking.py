#!/usr/bin/env python3
"""
Test script for improved document chunking and RAG queries.

Usage:
    python test_improved_chunking.py --ingest    # Re-ingest documents
    python test_improved_chunking.py --query     # Test sample queries
    python test_improved_chunking.py --all       # Do both
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Add ingestion and orchestrator to path
sys.path.insert(0, str(Path(__file__).parent / 'ingestion'))
sys.path.insert(0, str(Path(__file__).parent / 'orchestrator'))


async def ingest_documents():
    """Re-ingest example documents with improved chunking."""
    from document_processor import DocumentProcessor
    from vector_store import VectorStore
    import uuid

    print("\n" + "="*80)
    print("RE-INGESTING DOCUMENTS WITH IMPROVED CHUNKING")
    print("="*80)

    processor = DocumentProcessor()
    vector_store = VectorStore()

    # Documents to ingest
    documents = [
        ('example-documents/2. Built Environment - Land Use_202012301431288619.pdf', '.pdf'),
        ('example-documents/B1 - Land Use (2)_202012301440518200.pdf', '.pdf'),
        ('example-documents/city-council-minutes.pdf', '.pdf'),
    ]

    for doc_path, extension in documents:
        try:
            print(f"\n📄 Processing: {Path(doc_path).name}")

            with open(doc_path, 'rb') as f:
                content = f.read()

            # Process document
            chunks = processor.process_document(content, extension, Path(doc_path).name)

            # Generate document ID
            document_id = str(uuid.uuid4())

            # Store in vector database
            await vector_store.store_chunks(chunks, document_id, Path(doc_path).name)

            print(f"   ✅ Created {len(chunks)} chunks")
            print(f"   ✅ Document type: {chunks[0]['metadata']['document_type']}")
            print(f"   ✅ Stored in Qdrant with ID: {document_id[:8]}...")

        except Exception as e:
            print(f"   ❌ Error: {e}")

    print("\n" + "="*80)
    print("✨ Ingestion complete!")
    print("="*80)


async def test_queries():
    """Test sample queries against the RAG system."""
    from rag_service import RAGService

    print("\n" + "="*80)
    print("TESTING RAG QUERIES")
    print("="*80)

    rag_service = RAGService()

    # Sample queries
    queries = [
        "What are the land use goals for Hopkins?",
        "What does GOAL 1 say about development?",
        "Tell me about transit-oriented development in Hopkins",
        "What is the population forecast for Hopkins through 2040?",
        "What does the Metropolitan Council grant agreement cover?",
    ]

    for i, question in enumerate(queries, 1):
        print(f"\n{'='*80}")
        print(f"QUERY {i}: {question}")
        print('='*80)

        try:
            result = await rag_service.query(question, max_chunks=3)

            print(f"\n📝 ANSWER:")
            print(result['answer'])

            print(f"\n📚 SOURCES ({len(result['sources'])}):")
            for j, source in enumerate(result['sources'], 1):
                print(f"   {j}. {source['filename']}")
                print(f"      Score: {source['similarity_score']:.3f}")
                print(f"      Preview: {source['preview'][:100]}...")

        except Exception as e:
            print(f"❌ Error: {e}")

    print("\n" + "="*80)
    print("✨ Query testing complete!")
    print("="*80)


async def compare_chunking():
    """Compare old vs new chunking on sample document."""
    print("\n" + "="*80)
    print("CHUNKING COMPARISON")
    print("="*80)

    # This would require keeping the old chunking code around
    # For now, just show the new stats
    print("\nSee CHUNKING_IMPROVEMENTS_SUMMARY.md for detailed before/after comparison")


def main():
    parser = argparse.ArgumentParser(description='Test improved document chunking')
    parser.add_argument('--ingest', action='store_true', help='Re-ingest documents')
    parser.add_argument('--query', action='store_true', help='Test sample queries')
    parser.add_argument('--all', action='store_true', help='Run all tests')

    args = parser.parse_args()

    # Default to --all if no args
    if not (args.ingest or args.query or args.all):
        args.all = True

    if args.all:
        args.ingest = True
        args.query = True

    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                  HOPKINS GPT - IMPROVED CHUNKING TEST                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)

    try:
        if args.ingest:
            asyncio.run(ingest_documents())

        if args.query:
            print("\n⏳ Waiting 2 seconds for ingestion to complete...")
            asyncio.run(asyncio.sleep(2))
            asyncio.run(test_queries())

        print("\n✅ All tests complete!")
        print("\n📊 For detailed metrics, see: CHUNKING_IMPROVEMENTS_SUMMARY.md")

    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
Manage documents in the Hopkins GPT system.

Helps identify and remove duplicate documents.
"""

import asyncio
import sys
from collections import defaultdict
from typing import List, Dict
import aiohttp


async def list_documents(ingestion_url: str = "http://localhost:8001") -> List[Dict]:
    """
    List all documents in the system.

    Args:
        ingestion_url: Base URL of the ingestion service

    Returns:
        List of document dictionaries
    """
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(f"{ingestion_url}/documents") as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('documents', [])
                else:
                    print(f"❌ Failed to fetch documents: {response.status}")
                    return []
        except Exception as e:
            print(f"❌ Error connecting to ingestion service: {e}")
            return []


async def delete_document(
    document_id: str,
    ingestion_url: str = "http://localhost:8001"
) -> Dict:
    """
    Delete a document by ID.

    Args:
        document_id: Document ID to delete
        ingestion_url: Base URL of the ingestion service

    Returns:
        Response from the server
    """
    async with aiohttp.ClientSession() as session:
        try:
            async with session.delete(f"{ingestion_url}/documents/{document_id}") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    print(f"❌ Failed to delete document: {error_text}")
                    return {"error": error_text}
        except Exception as e:
            print(f"❌ Error deleting document: {e}")
            return {"error": str(e)}


def find_duplicates(documents: List[Dict]) -> Dict[str, List[Dict]]:
    """
    Find duplicate documents by filename.

    Args:
        documents: List of document dictionaries

    Returns:
        Dictionary mapping filenames to list of duplicate documents
    """
    filename_map = defaultdict(list)

    for doc in documents:
        filename_map[doc['filename']].append(doc)

    # Only return filenames with duplicates
    return {
        filename: docs
        for filename, docs in filename_map.items()
        if len(docs) > 1
    }


def print_documents(documents: List[Dict], title: str = "Documents"):
    """Print a formatted list of documents."""
    print()
    print("=" * 80)
    print(title)
    print("=" * 80)

    if not documents:
        print("No documents found.")
        return

    for i, doc in enumerate(documents, 1):
        print(f"\n{i}. {doc['filename']}")
        print(f"   ID: {doc['document_id']}")
        print(f"   Chunks: {doc['chunks']}")


def print_duplicates(duplicates: Dict[str, List[Dict]]):
    """Print a formatted list of duplicates."""
    print()
    print("=" * 80)
    print("DUPLICATE DOCUMENTS")
    print("=" * 80)

    if not duplicates:
        print("\n✅ No duplicates found!")
        return

    print(f"\n⚠️  Found {len(duplicates)} filename(s) with duplicates:")

    for filename, docs in duplicates.items():
        print(f"\n📄 {filename} ({len(docs)} copies)")
        for i, doc in enumerate(docs, 1):
            print(f"   {i}. ID: {doc['document_id']} | Chunks: {doc['chunks']}")


async def interactive_delete(duplicates: Dict[str, List[Dict]], ingestion_url: str):
    """Interactively delete duplicate documents."""
    print()
    print("=" * 80)
    print("DELETE DUPLICATES")
    print("=" * 80)

    for filename, docs in duplicates.items():
        print(f"\n📄 {filename} ({len(docs)} copies)")

        # Show all copies with numbers
        for i, doc in enumerate(docs, 1):
            print(f"   {i}. ID: {doc['document_id'][:8]}... | Chunks: {doc['chunks']}")

        # Ask which ones to keep/delete
        print(f"\nWhich copy would you like to KEEP? (1-{len(docs)}, or 's' to skip)")
        choice = input("> ").strip().lower()

        if choice == 's':
            print("Skipped.")
            continue

        try:
            keep_index = int(choice) - 1
            if keep_index < 0 or keep_index >= len(docs):
                print(f"❌ Invalid choice. Skipping {filename}")
                continue

            # Delete all except the chosen one
            kept_doc = docs[keep_index]
            to_delete = [doc for i, doc in enumerate(docs) if i != keep_index]

            print(f"\n✅ Keeping: {kept_doc['document_id'][:8]}... ({kept_doc['chunks']} chunks)")
            print(f"🗑️  Will delete {len(to_delete)} duplicate(s):")

            for doc in to_delete:
                print(f"   - {doc['document_id'][:8]}... ({doc['chunks']} chunks)")

            confirm = input("\nConfirm deletion? (y/n) > ").strip().lower()
            if confirm != 'y':
                print("Cancelled.")
                continue

            # Perform deletions
            for doc in to_delete:
                result = await delete_document(doc['document_id'], ingestion_url)
                if 'error' not in result:
                    print(f"   ✅ Deleted {doc['document_id'][:8]}... ({result.get('chunks_deleted', 0)} chunks)")
                else:
                    print(f"   ❌ Failed to delete {doc['document_id'][:8]}...")

        except ValueError:
            print(f"❌ Invalid input. Skipping {filename}")
            continue

    print("\n✅ Done!")


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Manage documents in Hopkins GPT system"
    )
    parser.add_argument(
        "--ingestion-url",
        type=str,
        default="http://localhost:8001",
        help="URL of the ingestion service (default: http://localhost:8001)"
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # List command
    subparsers.add_parser('list', help='List all documents')

    # Find duplicates command
    subparsers.add_parser('duplicates', help='Find duplicate documents')

    # Delete duplicates command
    subparsers.add_parser(
        'delete-duplicates',
        help='Interactively delete duplicate documents'
    )

    # Delete by ID command
    delete_parser = subparsers.add_parser('delete', help='Delete a document by ID')
    delete_parser.add_argument('document_id', help='Document ID to delete')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Fetch documents
    documents = await list_documents(args.ingestion_url)

    if not documents and args.command != 'list':
        print("❌ No documents found or unable to connect to service")
        return 1

    # Execute command
    if args.command == 'list':
        print_documents(documents, f"All Documents ({len(documents)} total)")

    elif args.command == 'duplicates':
        duplicates = find_duplicates(documents)
        print_duplicates(duplicates)

    elif args.command == 'delete-duplicates':
        duplicates = find_duplicates(documents)
        print_duplicates(duplicates)

        if duplicates:
            print()
            confirm = input("Start interactive deletion? (y/n) > ").strip().lower()
            if confirm == 'y':
                await interactive_delete(duplicates, args.ingestion_url)
            else:
                print("Cancelled.")

    elif args.command == 'delete':
        result = await delete_document(args.document_id, args.ingestion_url)
        if 'error' not in result:
            print(f"✅ Successfully deleted document {args.document_id}")
            print(f"   Removed {result.get('chunks_deleted', 0)} chunks")
        else:
            print(f"❌ Failed to delete document")
            return 1

    return 0


if __name__ == "__main__":
    try:
        exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\n\n⚠️  Cancelled by user")
        exit(1)

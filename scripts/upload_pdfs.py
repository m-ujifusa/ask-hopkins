#!/usr/bin/env python3
"""
Upload Hopkins 2040 Comprehensive Plan PDFs to the ingestion service.

This script requires: pip install aiohttp
"""

import asyncio
import sys
from pathlib import Path
from typing import List, Dict
import aiohttp


async def upload_file(session: aiohttp.ClientSession, file_path: Path, ingestion_url: str) -> Dict:
    """
    Upload a single PDF file to the ingestion service.

    Args:
        session: aiohttp client session
        file_path: Path to the PDF file
        ingestion_url: Base URL of the ingestion service

    Returns:
        Response data from the ingestion service
    """
    print(f"📤 Uploading: {file_path.name}")

    try:
        with open(file_path, 'rb') as f:
            data = aiohttp.FormData()
            data.add_field('file', f, filename=file_path.name, content_type='application/pdf')

            async with session.post(f"{ingestion_url}/ingest", data=data, timeout=aiohttp.ClientTimeout(total=300)) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ SUCCESS: {file_path.name}")
                    print(f"    Document ID: {result.get('document_id', 'N/A')}")
                    print(f"    Chunks: {result.get('chunks_created', 'N/A')}")
                    print()
                    return result
                else:
                    error_text = await response.text()
                    print(f"❌ FAILED: {file_path.name}")
                    print(f"    Status: {response.status}")
                    print(f"    Error: {error_text}")
                    print()
                    return {"error": error_text, "status": response.status, "filename": file_path.name}
    except Exception as e:
        print(f"❌ ERROR uploading {file_path.name}: {e}")
        print()
        return {"error": str(e), "filename": file_path.name}


async def upload_all_pdfs(docs_dir: Path, ingestion_url: str = "http://localhost:8001") -> List[Dict]:
    """
    Upload all PDF files in the directory to the ingestion service.

    Args:
        docs_dir: Path to the comprehensive-plan directory
        ingestion_url: Base URL of the ingestion service

    Returns:
        List of upload results
    """
    print("=" * 80)
    print("HOPKINS 2040 DOCUMENT UPLOAD")
    print("=" * 80)
    print(f"Ingestion Service URL: {ingestion_url}")
    print(f"Document Directory: {docs_dir.absolute()}")
    print()

    # Get all PDF files
    pdf_files = sorted(docs_dir.glob("*.pdf"))

    if not pdf_files:
        print("⚠️  No PDF files found in directory")
        return []

    print(f"Found {len(pdf_files)} PDF files to upload")
    print()

    results = []
    async with aiohttp.ClientSession() as session:
        # Check if ingestion service is healthy
        print("Checking ingestion service health...")
        try:
            async with session.get(f"{ingestion_url}/health", timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status != 200:
                    print(f"❌ Ingestion service not healthy: {response.status}")
                    return []
                print("✅ Ingestion service is healthy")
                print()
        except Exception as e:
            print(f"❌ Cannot connect to ingestion service at {ingestion_url}")
            print(f"    Error: {e}")
            print()
            print("Make sure the ingestion service is running:")
            print("    cd ingestion")
            print("    uvicorn main:app --port 8001")
            print()
            return []

        # Upload files sequentially (to avoid overwhelming the service)
        for i, pdf_file in enumerate(pdf_files, 1):
            print(f"[{i}/{len(pdf_files)}]")
            result = await upload_file(session, pdf_file, ingestion_url)
            results.append(result)

            # Small delay between uploads
            await asyncio.sleep(0.5)

    return results


def print_summary(results: List[Dict]):
    """Print summary of upload results."""
    print("=" * 80)
    print("UPLOAD SUMMARY")
    print("=" * 80)

    successful = [r for r in results if "error" not in r]
    failed = [r for r in results if "error" in r]

    print(f"✅ Successful: {len(successful)}")
    print(f"❌ Failed: {len(failed)}")
    print(f"📊 Total: {len(results)}")

    if successful:
        total_chunks = sum(r.get('chunks_created', 0) for r in successful)
        print(f"📦 Total chunks created: {total_chunks}")

    if failed:
        print()
        print("Failed uploads:")
        for r in failed:
            print(f"  - {r.get('filename', 'Unknown')}: {r.get('error', 'Unknown error')}")

    print()


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Upload Hopkins 2040 Comprehensive Plan PDFs to ingestion service"
    )
    parser.add_argument(
        "--docs-dir",
        type=str,
        default="docs/comprehensive-plan",
        help="Path to the comprehensive-plan directory (default: docs/comprehensive-plan)"
    )
    parser.add_argument(
        "--ingestion-url",
        type=str,
        default="http://localhost:8001",
        help="URL of the ingestion service (default: http://localhost:8001)"
    )

    args = parser.parse_args()

    # Get the docs directory
    docs_dir = Path(args.docs_dir)
    if not docs_dir.exists():
        print(f"❌ Directory not found: {docs_dir}")
        return 1

    # Upload files
    results = await upload_all_pdfs(docs_dir, args.ingestion_url)

    if results:
        print_summary(results)

    return 0


if __name__ == "__main__":
    try:
        exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\n\n⚠️  Upload cancelled by user")
        exit(1)

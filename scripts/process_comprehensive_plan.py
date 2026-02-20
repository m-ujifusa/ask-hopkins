#!/usr/bin/env python3
"""
Process Hopkins 2040 Comprehensive Plan documents.

This script:
1. Renames PDF files to have clear, user-friendly names
2. Uploads all PDFs to the ingestion service
"""

import os
import sys
import asyncio
from pathlib import Path
import aiohttp
from typing import Dict, List

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


# Mapping of old filenames to new clean names
FILENAME_MAPPING = {
    # Main chapters (numbered)
    "1. Introduction_202012301431565184.pdf": "hopkins-2040-introduction.pdf",
    "2. Built Environment - Land Use_202012301431288619.pdf": "hopkins-2040-land-use.pdf",
    "3. Built Environment - Transportation_202012301432184873.pdf": "hopkins-2040-transportation.pdf",
    "4. Built Environment - Housing_202012301432395187.pdf": "hopkins-2040-housing.pdf",
    "5. Social Environment - Quality of Life_202012301433310817.pdf": "hopkins-2040-quality-of-life.pdf",
    "6. Social Environment - Sense of Community_202012301433555038.pdf": "hopkins-2040-sense-of-community.pdf",
    "7. Natural Environment - Sustainability and Natural Resources_202012301434280666.pdf": "hopkins-2040-sustainability-and-natural-resources.pdf",
    "8. Natural Environment - Parks & Trails_202012301435061763.pdf": "hopkins-2040-parks-and-trails.pdf",
    "9. Economic Environment - Economic Competitiveness_202012301435326453.pdf": "hopkins-2040-economic-competitiveness.pdf",
    "10. Economic Environment - Downtown_202012301435570987.pdf": "hopkins-2040-downtown.pdf",
    "11. Implementation_202012301436345052.pdf": "hopkins-2040-implementation.pdf",

    # Appendices (A, B, C, etc.)
    "A1 - Community Profile (2)_202012301440286011.pdf": "hopkins-2040-appendix-a1-community-profile.pdf",
    "A2 - Community Engagement (2)_202012301447561676.pdf": "hopkins-2040-appendix-a2-community-engagement.pdf",
    "B1 - Land Use (2)_202012301440518200.pdf": "hopkins-2040-appendix-b1-land-use.pdf",
    "B2 - Transportation with app (1)_202012301439262880.pdf": "hopkins-2040-appendix-b2-transportation.pdf",
    "B3 - Housing (2)_202012301439573039.pdf": "hopkins-2040-appendix-b3-housing.pdf",
    "C1 - Quality of Life (2)_202012301440149916.pdf": "hopkins-2040-appendix-c1-quality-of-life.pdf",
    "C2 - Sense of Community (2)_202012301444068686.pdf": "hopkins-2040-appendix-c2-sense-of-community.pdf",
    "D1 - Sustainability and Natural Resources (2)_202012301444287126.pdf": "hopkins-2040-appendix-d1-sustainability-and-natural-resources.pdf",
    "D2 - Parks and Trails (1)_202012301444458690.pdf": "hopkins-2040-appendix-d2-parks-and-trails.pdf",
    "E1 - Economic Environment (1)_202012301443494624.pdf": "hopkins-2040-appendix-e1-economic-environment.pdf",
    "F1 - Implementation with app (1)_202012301447336361.pdf": "hopkins-2040-appendix-f1-implementation.pdf",
    "G1 - Comment Tracker (1)_202012301448116833.pdf": "hopkins-2040-appendix-g1-comment-tracker.pdf",
    "H1A - Approval Documents (1)_202012301449146839.pdf": "hopkins-2040-appendix-h1a-approval-documents.pdf",
    "WR1 - Water Resources Management with app (1)_202012301445469164.pdf": "hopkins-2040-appendix-wr1-water-resources-management.pdf",
    "WR2 - Water Supply with app (1)_202012301446295730.pdf": "hopkins-2040-appendix-wr2-water-supply.pdf",
    "WR3 - Sewer with app (1)_202012301446515576.pdf": "hopkins-2040-appendix-wr3-sewer.pdf",
}


def rename_files(docs_dir: Path, dry_run: bool = False) -> Dict[str, str]:
    """
    Rename PDF files to cleaner names.

    Args:
        docs_dir: Path to the comprehensive-plan directory
        dry_run: If True, only show what would be renamed without actually renaming

    Returns:
        Dictionary mapping old paths to new paths
    """
    renamed_files = {}

    print("=" * 80)
    print("FILE RENAMING")
    print("=" * 80)

    for old_name, new_name in FILENAME_MAPPING.items():
        old_path = docs_dir / old_name
        new_path = docs_dir / new_name

        if not old_path.exists():
            print(f"⚠️  SKIP: {old_name} (file not found)")
            continue

        if new_path.exists():
            print(f"⚠️  SKIP: {new_name} (already exists)")
            renamed_files[str(old_path)] = str(new_path)
            continue

        if dry_run:
            print(f"📝 WOULD RENAME:")
            print(f"   FROM: {old_name}")
            print(f"   TO:   {new_name}")
        else:
            try:
                old_path.rename(new_path)
                print(f"✅ RENAMED:")
                print(f"   FROM: {old_name}")
                print(f"   TO:   {new_name}")
                renamed_files[str(old_path)] = str(new_path)
            except Exception as e:
                print(f"❌ ERROR renaming {old_name}: {e}")

    print()
    return renamed_files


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

            async with session.post(f"{ingestion_url}/ingest", data=data) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ SUCCESS: {file_path.name}")
                    print(f"   Document ID: {result.get('document_id', 'N/A')}")
                    print(f"   Chunks: {result.get('chunks_created', 'N/A')}")
                    return result
                else:
                    error_text = await response.text()
                    print(f"❌ FAILED: {file_path.name}")
                    print(f"   Status: {response.status}")
                    print(f"   Error: {error_text}")
                    return {"error": error_text, "status": response.status}
    except Exception as e:
        print(f"❌ ERROR uploading {file_path.name}: {e}")
        return {"error": str(e)}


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
    print("DOCUMENT UPLOAD")
    print("=" * 80)
    print(f"Ingestion Service URL: {ingestion_url}")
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
        try:
            async with session.get(f"{ingestion_url}/health") as response:
                if response.status != 200:
                    print(f"❌ Ingestion service not healthy: {response.status}")
                    return []
                print("✅ Ingestion service is healthy")
                print()
        except Exception as e:
            print(f"❌ Cannot connect to ingestion service at {ingestion_url}")
            print(f"   Error: {e}")
            print(f"   Make sure the service is running!")
            return []

        # Upload files sequentially (to avoid overwhelming the service)
        for pdf_file in pdf_files:
            result = await upload_file(session, pdf_file, ingestion_url)
            results.append(result)
            print()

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


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Process Hopkins 2040 Comprehensive Plan documents"
    )
    parser.add_argument(
        "--rename",
        action="store_true",
        help="Rename PDF files to cleaner names"
    )
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Upload PDF files to ingestion service"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Both rename and upload files"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without actually doing it (for rename only)"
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

    # Determine what to do
    should_rename = args.rename or args.all
    should_upload = args.upload or args.all

    if not should_rename and not should_upload:
        parser.print_help()
        print("\n⚠️  Please specify --rename, --upload, or --all")
        return

    # Get the docs directory
    docs_dir = Path(args.docs_dir)
    if not docs_dir.exists():
        print(f"❌ Directory not found: {docs_dir}")
        return

    print(f"📁 Working directory: {docs_dir.absolute()}")
    print()

    # Rename files
    if should_rename:
        rename_files(docs_dir, dry_run=args.dry_run)

    # Upload files
    if should_upload and not args.dry_run:
        results = await upload_all_pdfs(docs_dir, args.ingestion_url)
        print_summary(results)
    elif should_upload and args.dry_run:
        print("⚠️  Skipping upload in dry-run mode")


if __name__ == "__main__":
    asyncio.run(main())

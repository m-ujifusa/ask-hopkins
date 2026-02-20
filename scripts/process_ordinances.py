#!/usr/bin/env python3
"""
Process Hopkins Code of Ordinances PDF.

Uploads the ordinances document to the ingestion service and monitors processing.
"""
import requests
import time
import sys
from pathlib import Path

# Configuration
INGESTION_URL = "http://localhost:8001"
DOCS_DIR = Path(__file__).parent.parent / "docs" / "city-docs"


def upload_document(filepath: Path) -> dict:
    """
    Upload a single document to ingestion service.

    Args:
        filepath: Path to the PDF file

    Returns:
        Response JSON with document_id
    """
    print(f"Uploading: {filepath.name}")
    print(f"File size: {filepath.stat().st_size / (1024*1024):.2f} MB")

    with open(filepath, 'rb') as f:
        files = {'file': (filepath.name, f, 'application/pdf')}
        response = requests.post(f"{INGESTION_URL}/ingest", files=files)
        response.raise_for_status()
        return response.json()


def monitor_processing(document_id: str) -> bool:
    """
    Monitor processing status until complete or failed.

    Args:
        document_id: ID of the document being processed

    Returns:
        True if successful, False if failed
    """
    print(f"\nMonitoring processing for document ID: {document_id}")
    print("Status updates:")

    while True:
        try:
            response = requests.get(f"{INGESTION_URL}/processing-status/{document_id}")
            response.raise_for_status()
            status_data = response.json()

            status = status_data.get('status', 'unknown')
            print(f"  {status.upper()}", end='')

            if status == 'completed':
                print(f"\n✓ Processing complete!")
                print(f"  Chunks created: {status_data.get('chunks_count', 'unknown')}")
                return True
            elif status == 'failed':
                error = status_data.get('error', 'Unknown error')
                print(f"\n✗ Processing failed: {error}")
                return False
            else:
                print(".", end='', flush=True)
                time.sleep(2)

        except requests.exceptions.RequestException as e:
            print(f"\n✗ Error checking status: {e}")
            return False


def main():
    """Main processing function."""
    print("=" * 80)
    print("Hopkins Code of Ordinances Processing Script")
    print("=" * 80)

    # Check ingestion service is running
    try:
        response = requests.get(f"{INGESTION_URL}/health")
        response.raise_for_status()
        print("✓ Ingestion service is running\n")
    except requests.exceptions.RequestException as e:
        print(f"✗ Cannot connect to ingestion service at {INGESTION_URL}")
        print(f"  Error: {e}")
        print("\nMake sure the ingestion service is running:")
        print("  cd ingestion && python main.py")
        sys.exit(1)

    # Check ordinances file exists
    ordinances_file = DOCS_DIR / "hopkins-mn-code-of-ordinances.pdf"

    if not ordinances_file.exists():
        print(f"✗ Ordinances file not found: {ordinances_file}")
        print(f"\nExpected location: {ordinances_file.absolute()}")
        sys.exit(1)

    print(f"✓ Found ordinances file: {ordinances_file.name}\n")

    # Upload document
    try:
        result = upload_document(ordinances_file)
        doc_id = result.get('document_id')

        if not doc_id:
            print("✗ No document_id in response")
            print(f"Response: {result}")
            sys.exit(1)

        print(f"✓ Upload successful")
        print(f"  Document ID: {doc_id}")

        # Monitor processing
        success = monitor_processing(doc_id)

        if success:
            print("\n" + "=" * 80)
            print("SUCCESS: Ordinances processed and indexed!")
            print("=" * 80)
            print("\nYou can now query the ordinances through the RAG service.")
            print("Example query: 'What are the noise ordinance regulations?'")
            sys.exit(0)
        else:
            print("\n" + "=" * 80)
            print("FAILED: Processing did not complete successfully")
            print("=" * 80)
            sys.exit(1)

    except requests.exceptions.RequestException as e:
        print(f"\n✗ Upload failed: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n✗ Processing interrupted by user")
        sys.exit(1)


if __name__ == "__main__":
    main()

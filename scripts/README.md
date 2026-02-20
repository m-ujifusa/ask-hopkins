# Hopkins 2040 Comprehensive Plan Processing

This directory contains scripts for processing the Hopkins 2040 Comprehensive Plan documents.

## Quick Start

### Step 1: Rename PDFs to cleaner names
```bash
# Preview what will be renamed (recommended first)
python3 scripts/rename_pdfs.py --dry-run

# Actually rename the files
python3 scripts/rename_pdfs.py
```

### Step 2: Upload PDFs to ingestion service

**Option A: Using Docker Compose (Recommended)**
```bash
# Install upload script dependencies
pip install -r scripts/requirements.txt

# Start all services (Qdrant, ingestion, orchestrator, frontend)
docker-compose up -d

# Wait a few seconds for services to start, then upload
python3 scripts/upload_pdfs.py

# When done, you can stop services (or leave them running)
docker-compose down
```

**Option B: Manual local setup**
```bash
# Install dependencies
pip install -r scripts/requirements.txt
cd ingestion
pip install -r requirements.txt

# Start Qdrant vector database (requires Docker)
docker run -d -p 6333:6333 -p 6334:6334 qdrant/qdrant:latest

# In a separate terminal, start ingestion service
cd ingestion
uvicorn main:app --port 8001

# In another terminal, upload PDFs
python3 scripts/upload_pdfs.py
```

## Scripts

### 1. `rename_pdfs.py` - Standalone file renaming

Renames PDF files to clean, user-friendly names. No external dependencies required.

**Usage:**
```bash
# Preview changes
python3 scripts/rename_pdfs.py --dry-run

# Actually rename files
python3 scripts/rename_pdfs.py

# Custom directory
python3 scripts/rename_pdfs.py --docs-dir /path/to/pdfs
```

**What it does:**
- Main chapters: `1. Introduction_202012301431565184.pdf` → `hopkins-2040-introduction.pdf`
- Appendices: `A1 - Community Profile (2)_202012301440286011.pdf` → `hopkins-2040-appendix-a1-community-profile.pdf`

### 2. `upload_pdfs.py` - Upload to ingestion service

Uploads all PDF files in the directory to the ingestion service for processing.

**Prerequisites:**
```bash
pip install -r scripts/requirements.txt
```

**Usage:**
```bash
# Upload with default settings
python3 scripts/upload_pdfs.py

# Custom settings
python3 scripts/upload_pdfs.py \
  --docs-dir /path/to/pdfs \
  --ingestion-url http://localhost:8001
```

**What it does:**
1. Checks if ingestion service is healthy
2. Uploads each PDF sequentially
3. Shows progress with document ID and chunk count
4. Provides summary statistics

### 3. `manage_documents.py` - Document management

Manage documents in the system - list, find duplicates, and delete documents.

**Prerequisites:**
```bash
pip install -r scripts/requirements.txt
```

**Usage:**
```bash
# List all documents
python3 scripts/manage_documents.py list

# Find duplicate documents
python3 scripts/manage_documents.py duplicates

# Interactively delete duplicates (keeps one copy of each)
python3 scripts/manage_documents.py delete-duplicates

# Delete specific document by ID
python3 scripts/manage_documents.py delete <document-id>
```

**What it does:**
- Lists all documents with IDs and chunk counts
- Identifies duplicate filenames
- Interactively helps you choose which duplicates to keep/delete
- Deletes documents and all their chunks from the vector database

### 4. `process_comprehensive_plan.py` - All-in-one script

Combined script that can rename and/or upload in one go. Requires `aiohttp`.

**Usage:**
```bash
# Install dependencies
pip install -r scripts/requirements.txt

# Preview rename only
python3 scripts/process_comprehensive_plan.py --rename --dry-run

# Rename only
python3 scripts/process_comprehensive_plan.py --rename

# Upload only (requires ingestion service running)
python3 scripts/process_comprehensive_plan.py --upload

# Both rename and upload
python3 scripts/process_comprehensive_plan.py --all
```

## Naming Convention

All files use kebab-case naming (lowercase with dashes) for consistency and command-line friendliness:

**Main Chapters (11 files):**
- hopkins-2040-introduction.pdf
- hopkins-2040-land-use.pdf
- hopkins-2040-transportation.pdf
- hopkins-2040-housing.pdf
- hopkins-2040-quality-of-life.pdf
- hopkins-2040-sense-of-community.pdf
- hopkins-2040-sustainability-and-natural-resources.pdf
- hopkins-2040-parks-and-trails.pdf
- hopkins-2040-economic-competitiveness.pdf
- hopkins-2040-downtown.pdf
- hopkins-2040-implementation.pdf

**Appendices (16 files):**
- hopkins-2040-appendix-a1-community-profile.pdf
- hopkins-2040-appendix-a2-community-engagement.pdf
- hopkins-2040-appendix-b1-land-use.pdf
- hopkins-2040-appendix-b2-transportation.pdf
- hopkins-2040-appendix-b3-housing.pdf
- hopkins-2040-appendix-c1-quality-of-life.pdf
- hopkins-2040-appendix-c2-sense-of-community.pdf
- hopkins-2040-appendix-d1-sustainability-and-natural-resources.pdf
- hopkins-2040-appendix-d2-parks-and-trails.pdf
- hopkins-2040-appendix-e1-economic-environment.pdf
- hopkins-2040-appendix-f1-implementation.pdf
- hopkins-2040-appendix-g1-comment-tracker.pdf
- hopkins-2040-appendix-h1a-approval-documents.pdf
- hopkins-2040-appendix-wr1-water-resources-management.pdf
- hopkins-2040-appendix-wr2-water-supply.pdf
- hopkins-2040-appendix-wr3-sewer.pdf

## Troubleshooting

**`python: command not found`**
Use `python3` instead of `python`

**Ingestion service not available:**
```bash
# Option A: Use Docker Compose (easiest)
docker-compose up -d

# Option B: Manual setup
cd ingestion
pip install -r requirements.txt
uvicorn main:app --port 8001
```

**`ModuleNotFoundError: No module named 'aiohttp'`**
```bash
pip install -r scripts/requirements.txt
```

**Files already renamed:**
The scripts will skip files that are already renamed and use the existing names for upload.

**Permission errors:**
Make sure you have write permissions in the `docs/comprehensive-plan` directory.

# Testing Guide: Improved Document Chunking

## Quick Start

### Option 1: Using Docker (Recommended)

Start all services:
```bash
# Start Qdrant vector database
docker-compose up -d qdrant

# Start ingestion service
docker-compose up -d ingestion

# Start orchestrator service
docker-compose up -d orchestrator

# Start frontend
docker-compose up -d frontend
```

### Option 2: Manual Testing (Without Full Stack)

Test chunking improvements directly:
```bash
# Test chunking on example documents
python3 test_improved_chunking.py --ingest

# Test with sample queries (requires services running)
python3 test_improved_chunking.py --query

# Run both
python3 test_improved_chunking.py --all
```

## Testing Flow

### 1. Verify Services are Running

```bash
# Check if Qdrant is running
curl http://localhost:6333/collections

# Check if ingestion service is up
curl http://localhost:8001/health

# Check if orchestrator is up
curl http://localhost:8000/health
```

### 2. Upload Documents via API

```bash
# Upload a document
curl -X POST http://localhost:8001/ingest \
  -F "file=@example-documents/2. Built Environment - Land Use_202012301431288619.pdf"

# Check processing status
curl http://localhost:8001/processing-status

# List ingested documents
curl http://localhost:8001/documents
```

### 3. Test RAG Queries

Using curl:
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the land use goals for Hopkins?"}'
```

Using the frontend:
1. Open http://localhost:3000
2. Type a question in the chat interface
3. Observe the answer and sources

### 4. Monitor Chunk Quality

Check Qdrant directly:
```bash
# View collections
curl http://localhost:6333/collections

# View sample points
curl http://localhost:6333/collections/city_documents/points/scroll
```

## Sample Test Queries

### Comprehensive Plan Queries
- "What are the land use goals for Hopkins?"
- "What does GOAL 1 say about community development?"
- "What policies guide transit-oriented development?"
- "What is the population forecast for Hopkins through 2040?"
- "What land use categories are defined in the comprehensive plan?"
- "What are the density requirements for urban centers?"

### Council Minutes Queries
- "What does the Metropolitan Council grant agreement cover?"
- "What was recommended in the recent council report?"
- "Tell me about the Policy and Program Development grant"

### General Queries
- "How is Hopkins planning for future growth?"
- "What are the development priorities in Hopkins?"
- "What role does the Metropolitan Council play in Hopkins planning?"

## Validating Improvements

### Check 1: Document Type Detection
Upload a document and verify the `document_type` field in the response:
- Comprehensive plans should be: `comprehensive_plan`
- Council minutes should be: `council_minutes`

### Check 2: Chunk Quality
After ingestion, check the chunks:
```python
import sys
sys.path.insert(0, 'ingestion')
from vector_store import VectorStore
import asyncio

async def check_chunks():
    vs = VectorStore()
    docs = await vs.list_documents()
    print(f"Total documents: {len(docs)}")
    for doc in docs:
        print(f"  - {doc['filename']}: {doc['chunks']} chunks")

asyncio.run(check_chunks())
```

### Check 3: Header Pollution
Query for "Cultivate Hopkins" and see how many chunks are returned.
Should be minimal (only legitimate section titles).

### Check 4: Retrieval Quality
Ask a specific question and check:
1. Are the retrieved chunks relevant?
2. Do they contain clean, coherent text?
3. Is the LLM able to answer from the context?

## Expected Results

After improvements, you should see:

✅ **Document Type Detection**
- Comprehensive plans detected as `comprehensive_plan`
- Council minutes detected as `council_minutes`

✅ **Chunk Sizes**
- Min: ~200-300 chars (acceptable)
- Max: ~2,000-3,500 chars (within limits)
- Avg: ~1,000-1,500 chars (target range)
- 75-80% of chunks in 300-2,000 char range

✅ **Header Cleaning**
- 0% chunks with standalone "Cultivate Hopkins | Appendix..." headers
- 0% chunks with [Page X] markers
- Section titles preserved when semantically meaningful

✅ **Semantic Coherence**
- Goals kept with their policies
- Bullet lists grouped intelligently
- Council report metadata kept with actions
- Table data preserved

✅ **Retrieval Quality**
- Queries return relevant, focused chunks
- LLM generates accurate answers
- Source citations are meaningful

## Troubleshooting

### Issue: Services won't start
```bash
# Check if ports are in use
lsof -i :6333  # Qdrant
lsof -i :8001  # Ingestion
lsof -i :8000  # Orchestrator
lsof -i :3000  # Frontend

# View Docker logs
docker-compose logs qdrant
docker-compose logs ingestion
docker-compose logs orchestrator
```

### Issue: Chunking not improving
- Verify you're using the updated code
- Check that documents are being re-ingested (not using old chunks)
- Clear Qdrant collection and re-ingest:
  ```bash
  curl -X DELETE http://localhost:6333/collections/city_documents
  ```

### Issue: Poor retrieval results
- Check that embeddings are being generated correctly
- Verify Qdrant has the documents:
  ```bash
  curl http://localhost:6333/collections/city_documents
  ```
- Try different queries to test various document sections

### Issue: LLM not answering correctly
- Check the retrieved chunks (in response sources)
- Verify chunks contain relevant information
- Check LLM system prompt (orchestrator/rag_service.py)
- Verify API key is set: `echo $ANTHROPIC_API_KEY`

## Performance Testing

### Ingestion Speed
```bash
time curl -X POST http://localhost:8001/ingest \
  -F "file=@example-documents/2. Built Environment - Land Use_202012301431288619.pdf"
```
Expected: 1-3 seconds per document

### Query Speed
```bash
time curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the land use goals?"}'
```
Expected: 2-5 seconds per query

## Next Steps

After validating the improvements:

1. **Ingest full document library**
   - Upload all Hopkins comprehensive plan documents
   - Upload all council minutes
   - Upload any other city documents

2. **Production deployment**
   - Update Docker images
   - Deploy to production environment
   - Monitor metrics

3. **User testing**
   - Have real users test the system
   - Collect feedback on answer quality
   - Iterate on prompts and chunking if needed

## Getting Help

If you encounter issues:
1. Check logs: `docker-compose logs [service-name]`
2. Review CHUNKING_IMPROVEMENTS_SUMMARY.md for expected behavior
3. Verify all services are running: `docker-compose ps`
4. Check Qdrant is accessible: `curl http://localhost:6333`

## Resources

- **Summary of improvements**: `CHUNKING_IMPROVEMENTS_SUMMARY.md`
- **Code changes**: See git diff
- **Test script**: `test_improved_chunking.py`
- **Original analysis**: See planning agent outputs

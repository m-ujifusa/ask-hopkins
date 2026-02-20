# Hopkins GPT - Project Context for LLMs

## Project Overview

Hopkins GPT is a RAG (Retrieval-Augmented Generation) application that allows users to query city documents from Hopkins, MN. It processes comprehensive plans, council minutes, and other municipal documents to provide accurate, cited answers.

## Current Architecture

```
User -> Frontend (React) -> Nginx Proxy -> Orchestrator (FastAPI)
                                              |
                                              v
                                        Qdrant (Vector DB) <- Ingestion Service
                                              |
                                              v
                                        Claude (Anthropic API)
```

## Deployment

**Production**: AWS EC2 instance using Docker Compose
- Domain: ujifusa.org
- Instance info stored in: `.ec2-instance-id`, `.ec2-public-ip`
- SSH key: `~/.ssh/hopkins-gpt-key.pem`

**Deployment scripts** (in `scripts/`):
- `scripts/deploy-ec2.sh` - Creates EC2 instance with Docker
- `scripts/deploy-to-instance.sh` - Deploys app to EC2

**Local development**: `docker-compose up -d`

## Key Files

### Orchestrator Service (`orchestrator/`)
| File | Purpose |
|------|---------|
| `main.py` | FastAPI app with `/query` endpoint |
| `rag_service.py` | RAG logic, prompt engineering, Claude integration |
| `vector_client.py` | Qdrant client with cross-encoder reranking |

### Ingestion Service (`ingestion/`)
| File | Purpose |
|------|---------|
| `main.py` | FastAPI app with `/ingest` endpoint |
| `document_processor.py` | PDF text extraction, preprocessing |
| `chunking_strategies.py` | Document-type-aware chunking (comprehensive plans, council minutes) |
| `vector_store.py` | Qdrant vector storage, embedding generation |

### Frontend (`frontend/`)
- React application
- Served via nginx in production
- Proxies API requests to orchestrator/ingestion services

### Docker (`docker/`)
| File | Purpose |
|------|---------|
| `frontend.Dockerfile` | React build + nginx |
| `orchestrator.Dockerfile` | Orchestrator service |
| `orchestrator.cpu.Dockerfile` | Production (no GPU) |
| `ingestion.Dockerfile` | Ingestion service |
| `ingestion.cpu.Dockerfile` | Production (no GPU) |
| `nginx.conf` | Nginx config for frontend |

## Configuration

### Environment Variables
Required in `.env` file:
```
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
```

### Docker Compose
Single consolidated `docker-compose.yml` with profiles:
- **Production** (default): `docker compose up -d --build`
- **Development**: `docker compose --profile dev up -d --build`

## RAG Pipeline

1. **Document Ingestion**:
   - PDF uploaded to `/ingest` endpoint
   - Text extracted with PyPDF2/pdfplumber
   - Document type detected (comprehensive_plan, council_minutes, etc.)
   - Specialized chunker selected based on document type
   - Chunks embedded using sentence-transformers or OpenAI
   - Vectors stored in Qdrant

2. **Query Processing**:
   - User query received at `/query` endpoint
   - Query embedded
   - Top-K candidates retrieved from Qdrant
   - Cross-encoder reranks candidates
   - Top chunks sent as context to Claude
   - Response generated with source citations

## Key Technical Details

### Embedding Model
- Using `BAAI/bge-large-en-v1.5` (1024 dimensions) or OpenAI embeddings
- Qdrant collection: `city_documents`

### Chunking Strategy
- Document-type-aware chunking
- Hopkins-specific header/footer cleaning
- Sentence-aware boundaries
- Specialized chunkers:
  - `ComprehensivePlanChunker` - Goals, policies, bullets
  - `CouncilMinutesChunker` - Report boundaries, metadata

### Reranking
- Two-stage retrieval
- Stage 1: Vector similarity (top 20)
- Stage 2: Cross-encoder reranking (ms-marco-MiniLM-L-12-v2)
- Combined scoring: 30% vector + 70% reranking

### LLM Integration
- Anthropic Claude (claude-sonnet)
- Structured prompt with:
  - 6-step reasoning framework
  - Required source citations
  - Confidence assessment
  - Public-friendly language guidelines

## Common Tasks

### Redeploy to EC2
```bash
./scripts/deploy-to-instance.sh
```

### View production logs
```bash
ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$(cat .ec2-public-ip)
cd ~/hopkins-gpt && docker-compose logs -f
```

### Local development
```bash
docker compose --profile dev up -d --build
# Frontend: http://localhost:3001
# Orchestrator: http://localhost:8000
# Ingestion: http://localhost:8001
# Qdrant: http://localhost:6333
```

### Re-ingest documents
Upload documents via the frontend UI or:
```bash
curl -X POST http://localhost:8001/ingest -F "file=@document.pdf"
```

## Documentation Index

| Document | Content |
|----------|---------|
| `README.md` | Project overview and quick start |
| `CLAUDE.md` | This file - project context for LLMs |
| `project-docs/EC2-DEPLOYMENT.md` | Detailed EC2 deployment guide |
| `project-docs/SECURITY.md` | Security considerations |
| `project-docs/IMPROVEMENTS.md` | RAG improvements history |
| `project-docs/CHUNKING_IMPROVEMENTS_SUMMARY.md` | Chunking technical details |
| `project-docs/TESTING_GUIDE.md` | Testing procedures |

## Project History

This project evolved through several iterations:
1. Initial minikube/Kubernetes deployment (deprecated)
2. RAG improvements (better embeddings, chunking, reranking)
3. Hopkins-specific document chunking
4. EC2 deployment (current)

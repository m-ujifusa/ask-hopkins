# Ask Hopkins - City RAG Application

A Retrieval-Augmented Generation (RAG) application for accessing and summarizing city documents, meetings, and public information for Hopkins, MN.

## Architecture

```
Internet -> Route53 (ujifusa.org) -> EC2 Instance
                                      ├── Frontend (React + nginx)
                                      ├── Orchestrator (FastAPI + Claude)
                                      ├── Ingestion (FastAPI)
                                      └── Qdrant (Vector DB)
```

## Components

```
├── orchestrator/          # FastAPI service - RAG orchestration with Claude
├── ingestion/             # Document processing and chunking service
├── frontend/              # React UI
├── docker/                # Dockerfiles for all services
├── scripts/               # Deployment and utility scripts
└── project-docs/          # Project documentation
```

## Quick Start

### Prerequisites

1. **AWS CLI configured:**
   ```bash
   brew install awscli
   aws configure
   ```

2. **API Keys (set in environment or .env file):**
   ```bash
   export ANTHROPIC_API_KEY='sk-ant-...'
   export OPENAI_API_KEY='sk-...'  # For embeddings
   ```

### Deploy to EC2

```bash
# 1. Create EC2 instance
./scripts/deploy-ec2.sh

# 2. Deploy application to instance
./scripts/deploy-to-instance.sh
```

### Local Development

```bash
# Start all services with Docker Compose (dev profile)
docker compose --profile dev up -d --build

# Access frontend at http://localhost:3001
# Orchestrator API at http://localhost:8000
# Ingestion API at http://localhost:8001
# Qdrant UI at http://localhost:6333/dashboard
```

## Deployment Scripts

| Script | Purpose |
|--------|---------|
| `scripts/deploy-ec2.sh` | Creates AWS EC2 instance with Docker |
| `scripts/deploy-to-instance.sh` | Deploys application to EC2 instance |

## Configuration Files

| File | Purpose |
|------|---------|
| `docker-compose.yml` | Consolidated Docker Compose (use `--profile dev` for local) |
| `.env` | Environment variables (API keys) |
| `.env.example` | Template for environment variables |

## Managing EC2 Instance

```bash
# SSH to instance
ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$(cat .ec2-public-ip)

# View logs
cd ~/hopkins-gpt && docker compose logs -f

# Restart services
cd ~/hopkins-gpt && docker compose restart

# Redeploy after code changes
./scripts/deploy-to-instance.sh
```

## Documentation

| Document | Description |
|----------|-------------|
| `CLAUDE.md` | Project context for LLMs |
| `project-docs/EC2-DEPLOYMENT.md` | Detailed EC2 deployment guide |
| `project-docs/SECURITY.md` | Security considerations |
| `project-docs/IMPROVEMENTS.md` | RAG improvements history |
| `project-docs/CHUNKING_IMPROVEMENTS_SUMMARY.md` | Document chunking improvements |
| `project-docs/TESTING_GUIDE.md` | Testing procedures |

## Key Features

- **Specialized Document Chunking**: Custom chunkers for Hopkins comprehensive plans and council minutes
- **Cross-Encoder Reranking**: Two-stage retrieval with reranking for better relevance
- **BGE Embeddings**: Using BAAI/bge-large-en-v1.5 for high-quality embeddings
- **Source Citations**: LLM responses include document citations

## Tech Stack

- **Frontend**: React
- **Backend**: FastAPI (Python)
- **LLM**: Anthropic Claude
- **Embeddings**: OpenAI or sentence-transformers
- **Vector DB**: Qdrant
- **Deployment**: Docker Compose on EC2

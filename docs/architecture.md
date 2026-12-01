# Architecture

```
Internet -> Route53 -> EC2 instance
                        ├── Frontend (React + nginx)
                        ├── Orchestrator (FastAPI + Claude)
                        ├── Ingestion (FastAPI)
                        └── Qdrant (vector DB)
```

| Service | Directory | Role |
|---|---|---|
| Orchestrator | `orchestrator/` | RAG orchestration: retrieves chunks from Qdrant, answers with Claude. |
| Ingestion | `ingestion/` | Fetches city documents, chunks and embeds them into Qdrant. |
| Frontend | `frontend/` | React UI for asking questions. |

Dockerfiles for every service are in `docker/`; deploy and utility scripts are in `scripts/`.

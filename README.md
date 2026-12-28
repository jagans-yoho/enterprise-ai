# Multi-Tenant Enterprise AI Operations Platform

A containerized, multi-tenant FastAPI platform combining **Hybrid RAG** (real PDF ingestion + BM25 + Gemini API), a **Multi-Agent Orchestrator** with **Human-in-the-Loop (HITL)** approval workflows, security guards, and HMAC-SHA256 webhook verification.

## Features

- **Multi-Tenant Isolation:** Partitions ingested documents, RAG search results, and HITL approval queues by `tenant_id` and `allowed_roles`.
- **Real Document Ingestion:** Upload or ingest real local PDF files (`PyMuPDF`) with SHA-256 deduplication and chunking.
- **Hybrid RAG with Gemini API:** Searches indexed tenant chunks and generates cited responses via Gemini API, with built-in fallback text when no API key is configured.
- **Multi-Agent Orchestrator & HITL:** Runs async account research and ticket tools in parallel; queues `WRITE` / `SEND` actions for manual tenant-scoped approval.
- **Security & Compliance Guards:** Includes PII masking, prompt-injection detection, hourly per-tenant rate limiting, audit logging, and HMAC-SHA256 webhook signature verification.
- **Containerized Stack:** Docker Compose setup for the FastAPI service, worker, and supporting data stores (`db`, `redis`, `qdrant`, `mongo`).

## Project Structure

```text
C:\enterprise-ai\
├── config/
├── docs/
│   └── aws_runbook.md          # AWS deployment runbook (EC2, IAM, CloudWatch)
├── sample_docs/                # Local test PDFs (tenant_a_sla_policy.pdf, etc.)
├── src/
│   ├── api/
│   │   ├── main.py             # FastAPI app entry point
│   │   └── day3_routes.py      # Document upload, ingest, listing & RAG routes
│   ├── agents/
│   │   ├── guards.py           # PII masking, prompt-injection & rate-limit guards
│   │   └── workflow.py         # Async orchestrator, HITL queue & audit logger
│   ├── ingestion/
│   │   └── parser.py           # PyMuPDF text extraction, chunking & SHA-256 hashing
│   └── rag/
│       ├── hybrid_rag.py       # Tenant/role filtering & hybrid search
│       └── llm_client.py       # Gemini API client with fallback handling
├── tests/
│   └── test_day4_agents.py     # Unit tests for guards, orchestrator & HITL flow
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md

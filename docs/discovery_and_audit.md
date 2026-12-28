# Client Discovery, Data Audit & Risk Register

## 1. Problem Statement
Enterprise operations teams work across disconnected CRM/ticketing platforms (Salesforce, HubSpot, Jira, ServiceNow, Zendesk) and messy unstructured documents (PDFs, scanned forms, Word, Excel, HTML, CSV). Agents spend excessive time manually searching across silos, drafting follow-ups, and updating records—creating slow turnaround times, inconsistent responses, and compliance risk from unauthorized data access.

## 2. Current Workflow vs. Target State
- **Current:** Manual export/copy-paste across tools -> ad-hoc document search -> manual email/CRM updates -> no audit trail or tenant isolation.
- **Target:** Automated, idempotent connectors + async OCR/document ingestion -> permission-filtered Hybrid RAG -> guardrailed multi-agent workflows with Human-in-the-Loop (HITL) approvals for write/send actions.

## 3. User Personas
1. **Tenant Admin:** Configures connectors, manages RBAC roles, reviews audit logs and ingestion health.
2. **Operations Agent:** Queries unified knowledge base (Hybrid RAG), reviews AI-drafted outreach/tickets, approves/rejects HITL actions.
3. **Platform Engineer (FDE/DevOps):** Monitors `/health`, Celery worker queues, DLQ retries, latency SLAs, and AWS costs.

## 4. Measurable Success Metrics & SLAs
- **API availability:** >= 99.5% (excluding planned maintenance)
- **RAG query latency (p95):** <= 2.5 seconds
- **Cold-start Docker Compose startup:** < 10 minutes
- **Automated test coverage:** >= 80% via `pytest`
- **Multi-tenant data leakage:** 0 cross-tenant rows returned (enforced by PostgreSQL RLS + metadata filters)
- **RAG faithfulness/relevance:** Measurable improvement across >= 3 RAGAS variants on a 20–30 question golden dataset

## 5. Constraints
- Strict multi-tenant isolation (`tenant_id` + PostgreSQL Row Level Security).
- All `WRITE`/`SEND` agent actions require risk-tiered HITL approval before execution.
- No hardcoded secrets in Git; `.env.example` only.
- Cloud budget target: CloudWatch billing alarm at **$50/month**.

## 6. Data Audit Matrix
| Source | Format / Schema | Est. Volume | Completeness | Freshness | PII Risk | Ingestion Strategy |
|---|---|---|---|---|---|---|
| CRM (Salesforce / HubSpot) | REST JSON (accounts, leads, deals) | ~10k–100k records/tenant | ~90% (missing phone/notes) | Hourly / Webhook | High (email, phone) | OAuth 2.0 + incremental sync + `ON CONFLICT` |
| Ticketing (Jira / ServiceNow / Zendesk) | REST JSON (tickets, comments, status) | ~5k–50k tickets/tenant | ~85% (unstructured descriptions) | Near real-time | Medium (requester info) | Webhook HMAC-SHA256 + DLQ |
| Digital Docs (PDF, DOCX, HTML) | Unstructured text + tables | ~500–5,000 files/tenant | ~92% | Daily / On-upload | Medium | Celery + PyMuPDF / `python-docx` / BS4 + SHA-256 |
| Scanned PDFs | Image-based PDF | ~10% of uploads | ~70–85% (OCR noise) | On-upload | High | `pdf2image` + Tesseract OCR fallback |
| Spreadsheets (XLSX, CSV) | Multi-sheet tabular | ~200–1,000 files/tenant | ~80% (nulls, mixed types) | Daily / On-upload | Medium | Pandas + schema validation |

## 7. Risk Register
| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Cross-tenant data leak | Critical | Low | PostgreSQL RLS + JWT `tenant_id` scope + vector metadata filtering |
| Prompt injection via uploaded docs | High | Medium | System/data delimiter separation + input/output PII guards + read-only SQL templates |
| Unsafe autonomous CRM/email writes | High | Medium | Risk-tiered HITL `pending_action` DB queue + approval UI |
| Duplicate records from webhook retries | Medium | High | SHA-256 change hashing + idempotent upsert (`ON CONFLICT DO UPDATE`) |
| LLM / API cost spike | Medium | Medium | Hourly rate limits + response caching + `$50/month` AWS billing alarm |
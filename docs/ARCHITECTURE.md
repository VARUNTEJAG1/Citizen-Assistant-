# Agentic AI Citizen Assistant: Architecture (Step 0)

## 1. System architecture

```mermaid
flowchart LR
  subgraph Channels
    W[Web app - React] ; WA[WhatsApp webhook] ; IV[IVR webhook]
  end
  W --> API
  WA --> API
  IV --> API
  subgraph Backend [FastAPI]
    API[Routers + RBAC + audit] --> SVC[Services]
    API --> ORCH[LangGraph orchestrator]
    ORCH --> SUP[Supervisor] --> SAFE[Safety and Validation]
    SAFE --> RAGA[RAG Retrieval] --> GOV[Government Info]
    SAFE --> DOC[Document Processing]
    SAFE --> APP[Application Filling]
    SAFE --> APPT[Appointment Booking]
    SAFE --> PAY[Payment]
    SAFE --> TRK[Tracking]
    SAFE --> NOTI[Notification]
  end
  SVC --> PG[(PostgreSQL)]
  RAGA --> CH[(ChromaDB)]
  APP --> AD[Adapters: gov portal, appointments, payments, WhatsApp, IVR - SANDBOX_SIMULATED]
  ORCH --> LLM[Gemini via provider interface]
```

Every branch passes through the Safety agent. Submission and payment nodes use LangGraph interrupts, so they cannot run without an explicit confirmation message from the citizen.

## 2. ER schema

Tables: users, otp_codes, citizen_profiles, government_services, knowledge_documents, documents, application_drafts, applications, application_events, appointments, payments, notifications, audit_logs. `application_events` was added so the tracking agent has a real milestone history.

```mermaid
erDiagram
  users ||--o{ otp_codes : has
  users ||--o| citizen_profiles : has
  users ||--o{ application_drafts : starts
  users ||--o{ applications : owns
  users ||--o{ documents : uploads
  users ||--o{ appointments : books
  users ||--o{ payments : makes
  users ||--o{ notifications : receives
  users ||--o{ knowledge_documents : uploads
  government_services ||--o{ application_drafts : for
  government_services ||--o{ applications : for
  government_services ||--o{ appointments : for
  application_drafts ||--o{ documents : attaches
  application_drafts }o--o| applications : becomes
  applications ||--o{ application_events : timeline
  applications ||--o{ documents : has
  applications ||--o{ appointments : has
  applications ||--o{ payments : has
```

`audit_logs` has no foreign keys on purpose, so rows survive user deletion. A database trigger rejects UPDATE and DELETE on it. `payments` stores only gateway order and payment ids, never card data.

## 3. API inventory

Built and tested in Phase 1:

| Area | Endpoints |
|---|---|
| auth | POST register, request-otp, verify-otp; GET/PATCH me |
| citizen | GET/PUT profile |
| services | GET list (search), GET {code}; admin POST, PUT, DELETE (deactivate) |
| applications | POST/GET drafts, GET/PATCH/DELETE drafts/{id}; GET list, GET {id} with events |
| documents | POST upload, GET list, GET/DELETE {id} |
| records | GET appointments, payments, notifications; POST notifications/{id}/read |
| rag (Phase 2) | POST /api/rag/query; admin POST/DELETE /api/admin/knowledge-documents (upload and ingest) |
| admin | GET users, PATCH users/{id}; GET applications, audit-logs, knowledge-documents; PATCH knowledge verification |

Planned, with the phase that adds each:

| Phase | Endpoints |
|---|---|
| 3 | POST /api/chat, POST drafts/{id}/review, POST drafts/{id}/confirm-submit, appointments book/reschedule/cancel, payments create/confirm/verify, receipt, tracking by reference |
| 4 | POST /api/speech/transcribe and /synthesize, POST /api/webhooks/whatsapp and /ivr |
| 5 | Admin agent activity and integration health endpoints |

Citizens cannot submit an application yet. Submission arrives in Phase 3 together with the sandbox adapter, so there is no fake success endpoint in the meantime.

## 4. Folder structure

```
backend/app/{core,models,schemas,api/routes,services,adapters,rag,agents}
backend/alembic, backend/tests, sample_docs/, frontend/, docs/
```

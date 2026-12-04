from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (speech, webhooks, admin, appointments, applications, auth, chat, citizen, documents, knowledge, rag, payments, records,
                            services)
from app.core.config import get_settings
from app.services.errors import ServiceError

@asynccontextmanager
async def lifespan(_: FastAPI):
    # Builds the LangGraph graph and creates its checkpoint tables before any request holds a DB session.
    from app.agents.graph import get_graph
    get_graph()
    yield


app = FastAPI(title="Agentic AI Citizen Assistant", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in get_settings().cors_origins.split(",")],
    allow_methods=["*"], allow_headers=["*"],
)
for r in (auth, citizen, services, applications, documents, records, admin, knowledge, rag,
          appointments, payments, chat, speech, webhooks):
    app.include_router(r.router)


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok"}


@app.exception_handler(ServiceError)
async def service_error_handler(_: Request, exc: ServiceError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.message, "code": exc.code})

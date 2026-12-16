"""Local browser interface for the existing Transactional Agent Runtime.

Run from the repository root with: python -m uvicorn src.api:app
No changes to the CLI or existing transaction modules are required.
"""
from dataclasses import dataclass
from pathlib import Path
import logging
import sqlite3
import threading
import time
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

LOG = logging.getLogger(__name__)
RISK = {"create": "LOW", "modify": "MEDIUM", "delete": "HIGH"}
PREVIEW_TTL = 900
ROOT = Path(__file__).resolve().parents[1]


@dataclass
class Runtime:
    llm: object
    workflow: object
    checkpoints: object
    logger: object


def build_runtime():
    # The constructors and execution call below match the existing CLI.
    from src.sandbox import Sandbox
    from src.risk_classifier import RiskClassifier
    from src.checkpoint_manager import CheckpointManager
    from src.transaction_logger import TransactionLogger
    from src.transaction_manager import TransactionManager
    from src.simulated_agent import SimulatedAgent
    from src.llm_agent import GroqAgent
    from src.workflow_manager import WorkflowManager

    sandbox = Sandbox()
    checkpoints = CheckpointManager(sandbox)
    logger = TransactionLogger()
    manager = TransactionManager(sandbox, RiskClassifier(), checkpoints, logger)
    workflow = WorkflowManager(SimulatedAgent(manager), sandbox, checkpoints)
    # Initialization occurs on the first API request, not at import time.
    return Runtime(GroqAgent(), workflow, checkpoints, logger)


class PreviewRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=4000)


class ExecuteRequest(BaseModel):
    workflow_id: str
    approved_operation_ids: list[str] = Field(default_factory=list, max_length=5)
    delete_confirmation: str = ""


def normalized_record(row):
    data = dict(row)
    def get(*keys, default=""):
        return next((data[k] for k in keys if data.get(k) is not None), default)
    return {
        "id": str(get("id", "transaction_id")),
        "operation_id": str(get("operation_id", "request_id")),
        "operation_type": str(get("operation_type", "operation", "type")),
        "target": str(get("target", "filename", "file_path")),
        "status": str(get("status", "outcome", "result", default="UNKNOWN")).upper(),
        "risk": str(get("risk", "risk_level")),
        "message": str(get("message", "details", "error")),
        "timestamp": str(get("timestamp", "created_at", "time")),
    }


def read_transactions(runtime):
    # Read the transaction log directly; do not assume logger return tuple order.
    db = getattr(runtime.logger, "db_path", None) or getattr(runtime.checkpoints, "db_path", None)
    if not db or not Path(db).is_file():
        raise RuntimeError("Transaction database unavailable.")
    uri = Path(db).resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        conn.row_factory = sqlite3.Row
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        table = next((name for name in ("transactions", "transaction_logs", "transaction_log") if name in tables), None)
        if not table:
            raise RuntimeError("Transaction log table unavailable.")
        # table is selected exclusively from fixed identifiers.
        rows = conn.execute(f'SELECT * FROM "{table}" ORDER BY rowid DESC').fetchall()
    return [normalized_record(row) for row in rows]


def create_app(runtime_factory=build_runtime, frontend=None):
    app = FastAPI(title="Transactional Agent Runtime")
    runtime = None
    runtime_lock = threading.RLock()
    previews = {}
    frontend = Path(frontend or ROOT / "frontend")

    def get_runtime():
        nonlocal runtime
        with runtime_lock:
            if runtime is None:
                try:
                    runtime = runtime_factory()
                except Exception:
                    LOG.warning("Runtime initialization failed")
                    raise HTTPException(503, "Runtime initialization failed. Check the project environment and GROQ_API_KEY.")
            return runtime

    @app.middleware("http")
    async def protect_local_api(request: Request, call_next):
        # Intended for loopback only; block browsers from other origins and
        # requests with foreign Host headers (including DNS rebinding).
        if request.url.path.startswith("/api/"):
            host = request.url.hostname
            origin = request.headers.get("origin")
            allowed = {f"http://{request.headers.get('host')}", f"https://{request.headers.get('host')}"}
            if host not in {"localhost", "127.0.0.1", "testserver"} or (origin and origin not in allowed):
                return JSONResponse({"detail": "Local origin required."}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/health")
    def health():
        get_runtime()
        return {"status": "ok"}

    @app.get("/api/dashboard")
    def dashboard():
        rt = get_runtime()
        with runtime_lock:
            try:
                rows = read_transactions(rt)
            except (sqlite3.Error, RuntimeError):
                raise HTTPException(503, "Unable to read the existing transaction log. Check the database schema.")
            counts = {s: sum(row["status"] == s for row in rows)
                      for s in ("SUCCESS", "FAILED", "ROLLED_BACK", "RECOVERY_FAILED", "REJECTED", "APPROVAL_REQUIRED")}
            return {"total_transactions": len(rows), "counts": counts,
                    "transactions": rows[:100], "recovery": getattr(rt.checkpoints, "recovery_results", [])}

    @app.post("/api/workflows/preview")
    def preview(request: PreviewRequest):
        if not request.instruction.strip():
            raise HTTPException(400, "Enter an instruction first.")
        rt = get_runtime()
        with runtime_lock:
            try:
                operations = rt.llm.interpret_workflow(request.instruction)
                if not 1 <= len(operations) <= 5 or any(op["operation_type"] not in RISK for op in operations):
                    raise ValueError("Invalid workflow")
                preview_ops = [{**op, "step": index, "risk": RISK[op["operation_type"]]}
                               for index, op in enumerate(operations, 1)]
                if len({op["operation_id"] for op in operations}) != len(operations):
                    raise ValueError("Duplicate operation ids")
            except Exception:
                LOG.warning("Workflow planning failed")
                raise HTTPException(400, "Groq could not generate a valid workflow. Check your instruction and API configuration.")
            now = time.monotonic()
            for key, value in list(previews.items()):
                if now - value[0] > PREVIEW_TTL:
                    previews.pop(key)
            while len(previews) >= 50:
                previews.pop(next(iter(previews)))
            workflow_id = str(uuid.uuid4())
            previews[workflow_id] = (now, operations)
            return {"workflow_id": workflow_id, "operations": preview_ops, "total_steps": len(operations)}

    @app.delete("/api/workflows/preview/{workflow_id}")
    def discard(workflow_id: str):
        with runtime_lock:
            previews.pop(workflow_id, None)
        return {"status": "discarded"}

    @app.post("/api/workflows/execute")
    def execute(request: ExecuteRequest):
        rt = get_runtime()
        with runtime_lock:
            entry = previews.get(request.workflow_id)
            if entry is None or time.monotonic() - entry[0] > PREVIEW_TTL:
                previews.pop(request.workflow_id, None)
                raise HTTPException(404, "Preview expired or already used. Generate a new workflow.")
            operations = entry[1]
            required = {op["operation_id"] for op in operations if RISK[op["operation_type"]] != "LOW"}
            approved = set(request.approved_operation_ids)
            if approved != required:
                raise HTTPException(400, "Explicit approval is required for every modify and delete operation.")
            if any(op["operation_type"] == "delete" for op in operations) and request.delete_confirmation != "DELETE":
                raise HTTPException(400, "Type DELETE to confirm deletion.")
            # Consume before execution, even if it fails. Never automatically replay.
            previews.pop(request.workflow_id)
            try:
                return rt.workflow.execute_workflow(
                    operations, approval_handler=lambda result, op: op["operation_id"] in approved)
            except Exception:
                LOG.warning("Workflow execution raised an exception")
                raise HTTPException(500, "Execution was interrupted. Inspect transaction history and sandbox state before retrying.")

    # Same-origin static UI: no Node.js, CORS or second process required.
    app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
    return app


app = create_app()

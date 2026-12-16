# Nexus — dark dashboard for Transactional Agent Runtime

This package adds a local web frontend to your existing project. It uses FastAPI to serve the dashboard and call the existing GroqAgent and WorkflowManager. No Node.js, npm, second terminal, external frontend libraries or public deployment required.

## 1. Extract and merge

Download the ZIP to Downloads. With your terminal already at the root of Transactional-Agent-Runtime, run:

```bash
unzip -n ~/Downloads/transactional-runtime-nexus-dashboard.zip -d .
```

This adds new files without overwriting existing files. If any files were skipped because you installed an earlier frontend, back those files up and then copy the new versions of the specific dashboard files. You can also extract the ZIP in Finder and copy only the listed files into the appropriate folders.

**Do not replace the existing src or tests folders.** Merge just the following new files:
- `src/api.py`
- `frontend/index.html`
- `frontend/styles.css`
- `frontend/app.js`
- `tests/test_dashboard_api.py`
- `requirements-frontend-additions.txt`
- `FRONTEND_SETUP.md`

Keep the existing CLI, backend code, .env and all existing tests. If you already added an older dashboard, back up its frontend before using these files.

## 2. Install and run

In the existing VS Code terminal, with the virtual environment active, from the project root:

```bash
python -m pip install -r requirements-frontend-additions.txt
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 in your browser. Leave the terminal running. Stop with Ctrl+C.

Use the original project .env; never put the Groq API key in frontend code.
Do not run the CLI or another API process against the same sandbox simultaneously.

## 3. Demo

- Open Agent workspace and choose Create two files. Generate the workflow, review it, then execute it.
- Choose Test rollback. Review the plan, approve modification, and execute. For rollback to be triggered, missing_demo.txt must not already exist and temporary_demo.txt must not already exist.
- Review deletion: if summary_demo.txt exists, generate its deletion, check approval and type DELETE before executing.
- Open Transactions to view recorded statuses; Recovery center shows startup checkpoint recovery events.

The dashboard only counts actual SQLite transaction log records. Compensation currently may not be separately recorded by the underlying workflow manager. Persistent workflow-wide crash recovery is not implemented.

## 4. Tests

The included bridge tests use a fake runtime and SQLite database; they do not require Groq calls or your API key. The frontend requirements file includes httpx for FastAPI's test client.

```bash
python -m pip install httpx
python -m unittest discover -s tests -v
```

## Compatibility and scope

The bridge follows the constructors and WorkflowManager interface used by your working CLI. The exact GitHub source could not be inspected in the creation environment, so verify the live integration locally. The SQLite reader recognizes tables named transactions, transaction_logs or transaction_log and common column names. If the dashboard reports that it cannot read the existing log, share only the error and relevant logger code (never your API key).

The interface is intentionally local-only: no login, remote deployment, durable preview registry, or workflow-level crash recovery. Preview state lives in memory for 15 minutes; execution consumes the preview. A process crash may leave partial effects subject to the existing runtime recovery behavior. Do not expose this API to the public internet.

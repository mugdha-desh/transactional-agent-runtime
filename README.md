# Transactional Runtime for Reliable AI Agent Execution

## Overview

Transactional Runtime is a safety-focused execution layer for AI agents. It enables agents to perform file operations through a controlled environment with risk assessment, user approval, transaction logging, checkpointing, and rollback.

The system uses a Large Language Model (LLM) to interpret natural-language instructions and convert them into structured operations. These operations are validated and executed through a transactional runtime rather than being performed directly by the LLM.

## Key Features

- **LLM Integration:** Uses Groq API with the `openai/gpt-oss-20b` model to interpret natural-language instructions.
- **Structured Tool Calling:** Converts instructions into validated file operations.
- **Multi-Step Workflows:** Generates and executes workflows containing up to five sequential operations.
- **Risk Classification:** Classifies create, modify, and delete operations as LOW, MEDIUM, and HIGH risk respectively.
- **Approval Mechanism:** Requires explicit user approval for medium- and high-risk operations.
- **Sandboxed Execution:** Restricts file operations to a designated data directory.
- **Checkpoint Management:** Creates persistent backups before modification and deletion.
- **Workflow Rollback:** Reverses previously completed sandbox file operations when a later workflow step fails.
- **Crash Recovery:** Detects and restores pending checkpoints when the runtime restarts.
- **Transaction Logging:** Stores operation results and execution history in SQLite.
- **Automated Testing:** Includes unit and integration tests for LLM validation, transaction execution, recovery, and workflow rollback.

## System Architecture

The execution pipeline follows these stages:

1. User submits a natural-language instruction.
2. Groq LLM interprets the instruction and generates structured operations.
3. The runtime validates the generated operations.
4. Risk classification determines the required approval level.
5. Approved operations are passed to the transaction manager.
6. Checkpoints are created when required.
7. Operations execute inside the sandbox.
8. Transaction results are recorded in SQLite.
9. If a workflow step fails, previously completed operations are compensated in reverse order.

## Technology Stack

- Python 3.11
- Groq API
- `openai/gpt-oss-20b`
- SQLite
- python-dotenv
- unittest

## Project Structure

```text
Transactional-Agent-Runtime/
├── data/
├── checkpoints/
├── src/
│   ├── operation.py
│   ├── risk_classifier.py
│   ├── risk_policy.py
│   ├── sandbox.py
│   ├── checkpoint_manager.py
│   ├── transaction_logger.py
│   ├── transaction_manager.py
│   ├── simulated_agent.py
│   ├── llm_agent.py
│   ├── workflow_manager.py
│   └── main.py
├── tests/
│   ├── test_transaction_manager.py
│   ├── test_simulated_agent.py
│   ├── test_llm_agent.py
│   └── test_workflow_manager.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup and Execution

### 1. Clone the repository

```bash
git clone https://github.com/mugdha-desh/transactional-agent-runtime.git
cd transactional-agent-runtime
```

### 2. Create and activate a virtual environment

```bash
python3.11 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the API key

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Do not commit the `.env` file.

### 5. Run the application

```bash
python -m src.main
```

Enter instructions in natural language. Type `EXIT` to close the application.

## Running Tests

Run the complete test suite:

```bash
python -m unittest discover -s tests -v
```

## Current Evaluation

The implementation has been tested for:

- Successful single-operation execution.
- Successful multi-step workflow execution.
- Rejection of unsafe file paths.
- Invalid and oversized LLM-generated operations.
- Risk-based approval.
- Checkpoint restoration.
- Persistent recovery after restart.
- Rollback after execution failures.
- Rollback of previously completed workflow operations.

The current test suite contains 17 automated tests.

## Scope and Limitations

The current implementation supports sandboxed filesystem operations: create, modify, and delete.

Workflow rollback compensates completed filesystem operations within the sandbox. It does not guarantee reversal of external or irreversible side effects such as emails, payments, or third-party API calls.

The current workflow-level compensation process operates within the running application. Persistent recovery of an entire multi-step workflow after an application crash is a planned extension.

## Future Enhancements

- Persistent workflow-level recovery and execution journals.
- Dependency-aware operation scheduling and rollback.
- Expanded policy-based risk assessment.
- Support for database and external API operations.
- Improved audit reporting and execution metrics.
- Fault-injection and performance evaluation.


# Transactional Runtime for Reliable AI Agent Execution

## Overview

A Python-based transactional safety framework that introduces controlled execution, risk assessment, persistent checkpoints and recovery mechanisms for AI agent workflows.

The system integrates an LLM to interpret natural-language instructions and convert them into structured tool operations. These operations are processed through a transactional execution layer before interacting with the sandboxed environment.

## Problem Statement

AI agents can perform operations such as file creation, modification and deletion. Uncontrolled execution, incorrect tool calls or unexpected failures can result in data loss and inconsistent system states.

## Proposed Solution

The framework introduces a transactional safety layer between an AI agent and its execution environment.

It evaluates operation risk, enforces approval policies, creates persistent checkpoints and supports rollback and recovery after execution failures or application restarts.

## Architecture

1. User provides a natural-language instruction.
2. Groq LLM interprets the instruction.
3. The LLM generates a structured tool operation.
4. The Simulated Agent submits the operation.
5. The Transaction Manager evaluates its risk.
6. Risk Policy determines whether approval is required.
7. The Sandbox executes the permitted operation.
8. Checkpoint Manager supports recovery.
9. Transaction Logger maintains transaction history.

## Implemented Features

- Natural-language instruction interpretation using Groq.
- Structured tool calling for file operations.
- Operation validation and path traversal protection.
- Risk classification for create, modify and delete operations.
- Risk-based user approval.
- Sandboxed file execution.
- Persistent SQLite checkpoint metadata.
- Automatic recovery of pending checkpoints on startup.
- Rollback after execution failures.
- SQLite-based transaction logging.
- Automated unit and integration tests.

## Technology Stack

- Python 3.11
- Groq API
- SQLite
- Python-dotenv
- Unittest
- Git and GitHub

## Project Structure

```text
Transactional-Agent-Runtime/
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
│   └── main.py
├── tests/
│   ├── test_transaction_manager.py
│   ├── test_simulated_agent.py
│   └── test_llm_agent.py
├── data/
├── checkpoints/
├── requirements.txt
├── .gitignore
└── README.md
```

## Setup

Create and activate a virtual environment:

```bash
python3.11 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Run the application:

```bash
python -m src.main
```

## Testing

Run the complete test suite:

```bash
python -m unittest discover -s tests -v
```

The automated tests use mocked LLM responses and do not require live API calls.

## Evaluation Metrics

- Recovery success rate
- Unrecovered modification rate
- Rollback latency
- Transaction execution overhead
- Operation validation success rate

## Future Enhancements

- Multi-step agent workflows.
- Dependency-aware transaction execution.
- Reverse-order rollback for dependent operations.
- More granular risk assessment.
- Transaction performance benchmarking.
- Extended LLM tool integration.

## Project Status

Development in progress.

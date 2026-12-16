# Transactional Runtime for Reliable AI Agent Execution

## Overview
A Python-based transactional safety layer designed to improve the reliability and recoverability of autonomous AI agent workflows.

The system intercepts tool-operation requests, evaluates their risk, creates checkpoints before execution and supports rollback or compensating actions when failures occur.

## Problem Statement
Autonomous agents can perform operations such as file creation, modification and deletion. Unintended actions or execution failures may leave the environment in an inconsistent state, resulting in data loss or incomplete operations.

## Proposed Approach
The system introduces a controlled execution layer between an agent and its tools. It manages operation validation, checkpoint creation, execution, recovery and persistent transaction logging.

## Initial Implementation
- Simulated agent instructions and structured tool requests.
- Risk classification based on operation impact and reversibility.
- Checkpoint creation before selected operations.
- Controlled file operations in a sandboxed environment.
- Rollback and recovery mechanisms.
- SQLite-based transaction history.
- Failure-injection testing.

## Technology Stack
- Python 3.11
- SQLite
- Git and GitHub
- Visual Studio Code

## Planned Extension
Integrate an LLM API to generate structured tool requests and route them through the transactional safety layer.

## Evaluation Metrics
- Recovery success rate
- Unrecovered modification rate
- Rollback latency
- Transaction execution overhead

## Project Status
Development in progress.
# Tongyi DeepResearch: Quick Start Guide

**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`
**Analysis Date:** 2025-11-18

## What is DeepResearch?

Tongyi DeepResearch is a **30.5 billion parameter agentic AI system** designed for deep, multi-source information-seeking tasks. It uses a Mixture of Experts (MoE) architecture with 3.3B parameters activated per token and supports 128K token context length.

## Key Findings at a Glance

### Strengths
- **Sophisticated ReAct Agent**: Well-implemented multi-turn reasoning with tool calling
- **Comprehensive Tool Ecosystem**: Search, Visit, Scholar, Python Interpreter, File Parser
- **Production-Ready**: Includes parallel inference, retry mechanisms, and error handling
- **Active Research**: Multiple WebAgent variants (WebDancer, WebSailor, WebWatcher, etc.)
- **State-of-the-Art Performance**: 31.5% on HLE, 72.8% on GAIA, 89.6% on FRAMES

### Areas for Improvement
- **No Test Suite**: Zero unit or integration tests found
- **Limited Documentation**: No API documentation or contribution guidelines
- **No CI/CD Pipeline**: Missing GitHub Actions or equivalent
- **Hardcoded Configuration**: Many values hardcoded instead of configurable
- **Security Concerns**: API keys in environment variables without rotation support

## Code Statistics

| Metric | Value |
|--------|-------|
| Total Lines of Code | 21,132 |
| Total Python Files | 121 |
| Total Dependencies | 189 |
| Main Inference Module | ~2,500 lines |
| Model Parameters | 30.5B (3.3B activated) |

## Architecture Overview

```
User Query → System Prompt → LLM (vLLM) → Tool Selection → Tool Execution → Response
                    ↑                            ↓
                    └────────── Feedback Loop ───┘
```

The system implements a **ReAct (Reasoning + Acting)** pattern with:
- Multi-turn conversations
- `<think>` tags for reasoning
- `<tool_call>` for tool invocation
- `<answer>` for final response

## Quick Start

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys (SERPER_KEY_ID, JINA_API_KEYS, etc.)
   ```

3. **Run Inference**:
   ```bash
   cd inference
   bash run_react_infer.sh
   ```

## Where to Go Next

1. **Understand Architecture**: Read [Blog 1: Architecture Overview](../blog-series/01-architecture-overview.md)
2. **Deep Dive into Agent**: Read [Blog 2: Deep Dive into MultiTurnReactAgent](../blog-series/02-deep-dive-agent.md)
3. **View Improvement Proposals**: Check the [RFC Prioritization Matrix](../rfcs/00-prioritization-matrix.md)
4. **Explore Diagrams**: See [Architecture Diagrams](../diagrams/architecture-overview.mermaid)

## Critical Files to Review

| File | Purpose | Location |
|------|---------|----------|
| `react_agent.py` | Main agent implementation | `inference/react_agent.py` |
| `run_multi_react.py` | Parallel inference runner | `inference/run_multi_react.py` |
| `prompt.py` | System prompts and tool definitions | `inference/prompt.py` |
| `.env.example` | Configuration template | `.env.example` |
| `requirements.txt` | All dependencies | `requirements.txt` |

## Top 5 Recommendations

1. **Add Testing Framework** (RFC-0001): Critical for maintainability
2. **Implement Configuration Management** (RFC-0002): Replace hardcoded values
3. **Add Observability** (RFC-0003): Implement structured logging and metrics
4. **Improve Error Handling** (RFC-0004): Create consistent error types
5. **Create API Documentation** (RFC-0005): Document all tools and interfaces

---

*For detailed analysis, continue to the blog series and RFCs in this directory.*

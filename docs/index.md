# DeepResearch Documentation

Welcome to the DeepResearch documentation. DeepResearch is a multi-turn ReAct agent designed for deep information seeking tasks.

## Overview

DeepResearch is an agentic large language model featuring 30.5 billion total parameters, with only 3.3 billion activated per token. It is specifically designed for **long-horizon, deep information-seeking** tasks.

## Key Features

- **Multi-turn Reasoning**: Implements a ReAct (Reasoning + Acting) loop for iterative research
- **Rich Tool Suite**: Includes search, web page reading, Python execution, and file parsing
- **Production Ready**: Battle-tested with retry logic, timeout handling, and error recovery

## Quick Links

- [Installation Guide](getting-started/installation.md)
- [Quick Start Tutorial](getting-started/quickstart.md)
- [API Reference](api/agent.md)
- [Creating Custom Tools](guides/creating-tools.md)

## Architecture

```
┌─────────────────────────────────────┐
│     MultiTurnReactAgent             │
│  ┌───────────────────────────────┐  │
│  │   ReAct Loop                  │  │
│  │   (Think → Act → Observe)     │  │
│  └───────────────────────────────┘  │
│              ↓                      │
│  ┌───────────────────────────────┐  │
│  │   Tool Executor               │  │
│  │   • Search     • Visit        │  │
│  │   • Python     • FileParser   │  │
│  └───────────────────────────────┘  │
└─────────────────────────────────────┘
```

## Supported Tools

| Tool | Description |
|------|-------------|
| `search` | Web search via Serper.dev API |
| `visit` | Webpage content extraction via Jina.ai |
| `PythonInterpreter` | Sandboxed Python code execution |
| `parse_file` | Document parsing (PDF, DOCX, etc.) |
| `google_scholar` | Academic paper search |

## Getting Help

- GitHub Issues: [github.com/Alibaba-NLP/DeepResearch/issues](https://github.com/Alibaba-NLP/DeepResearch/issues)
- WeChat Group: See [wechat.jpg](https://github.com/Alibaba-NLP/DeepResearch/blob/main/assets/wechat_new.jpg)

## Citation

```bibtex
@article{tongyidr,
  title={Tongyi DeepResearch Technical Report},
  author={Team, Tongyi DeepResearch and Li, Baixuan and Zhang, Bo and others},
  journal={arXiv preprint arXiv:2510.24701},
  year={2025}
}
```

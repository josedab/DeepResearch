# Repository Structure

**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Directory Tree with Descriptions

```
/home/user/DeepResearch/
├── Agent/                          # Agent training and scaling research
│   ├── AgentFounder/              # Continual pretraining for 30B agents
│   │   ├── assets/                # Training visualizations and diagrams
│   │   └── README.md              # Documentation for AgentFounder
│   └── AgentScaler/               # Environment scaling methodology
│       ├── assets/                # Framework diagrams
│       └── README.md              # AgentScaler documentation
│
├── WebAgent/                       # Family of web-based information seeking agents
│   ├── WebWalker/                 # LLM benchmarking for web traversal (ACL 2025)
│   │   ├── src/                   # Core implementation
│   │   │   ├── agent.py           # WebWalker agent
│   │   │   ├── app.py             # Web interface
│   │   │   ├── evaluate.py        # Evaluation scripts
│   │   │   ├── rag_system.py      # RAG implementation
│   │   │   ├── prompts.py         # Prompt templates
│   │   │   └── utils.py           # Utilities
│   │   └── README.md              # Documentation
│   │
│   ├── WebDancer/                 # Native agentic search (NeurIPS 2025)
│   │   ├── demos/                 # Interactive demos
│   │   ├── datasets/              # Training data
│   │   ├── scripts/               # Deployment scripts
│   │   └── requirements.txt       # Dependencies
│   │
│   ├── WebSailor/                 # Super-human reasoning agent
│   │   ├── src/                   # Source code
│   │   ├── dataset/               # SailorFog-QA benchmark
│   │   └── requirements.txt       # Dependencies
│   │
│   ├── WebSailor-V2/              # Improved WebSailor
│   │   └── README.md              # V2 documentation
│   │
│   ├── WebWatcher/                # Vision-language research agent
│   │   ├── infer/                 # Inference modules
│   │   │   └── evaluation/        # Evaluation suite
│   │   └── benchmark/             # Benchmark tests
│   │
│   ├── WebShaper/                 # Data synthesis framework
│   ├── WebResearcher/             # Long-horizon reasoning
│   ├── WebResummer/               # Context summarization
│   ├── WebLeaper/                 # Efficient information seeking
│   └── WebWeaver/                 # Dynamic outline generation
│
├── inference/                      # Main inference implementation
│   ├── react_agent.py             # MultiTurnReactAgent (248 lines)
│   ├── run_multi_react.py         # Parallel inference (229 lines)
│   ├── prompt.py                  # Prompts and tool schemas (52 lines)
│   ├── tool_search.py             # Web search via Serper (132 lines)
│   ├── tool_visit.py              # Webpage reading via Jina (256 lines)
│   ├── tool_scholar.py            # Google Scholar search
│   ├── tool_python.py             # Python sandbox execution (144 lines)
│   ├── tool_file.py               # File parsing wrapper
│   ├── run_react_infer.sh         # Main execution script
│   ├── file_tools/                # Advanced file processing
│   │   ├── file_parser.py         # Multi-format parser (579 lines)
│   │   ├── video_analysis.py      # Video processing
│   │   ├── video_agent.py         # Video agent
│   │   ├── idp.py                 # Alibaba IDP integration
│   │   └── utils.py               # File utilities
│   └── eval_data/                 # Evaluation datasets
│       └── file_corpus/           # Reference files
│
├── evaluation/                     # Benchmark evaluation
│   ├── evaluate_hle_official.py   # HLE benchmark
│   ├── evaluate_deepsearch_official.py  # DeepSearch benchmark
│   ├── prompt.py                  # Evaluation prompts
│   └── README.md                  # Evaluation documentation
│
├── assets/                         # Main project assets
├── .env.example                    # Configuration template
├── requirements.txt                # Dependencies (189 packages)
├── Tech_Report.pdf                 # Technical report
├── README.md                       # Main documentation
├── FAQ.md                          # Frequently asked questions
└── LICENSE                         # License file
```

## Key Files by Category

### Entry Points
| File | Lines | Description |
|------|-------|-------------|
| `inference/run_react_infer.sh` | ~100 | Shell script to start vLLM servers and run inference |
| `inference/run_multi_react.py` | 229 | Python entry point for parallel inference |

### Core Agent
| File | Lines | Description |
|------|-------|-------------|
| `inference/react_agent.py` | 248 | Main agent class with ReAct loop |
| `inference/prompt.py` | 52 | System prompts and tool definitions |

### Tools
| File | Lines | Description |
|------|-------|-------------|
| `inference/tool_search.py` | 132 | Google search via Serper.dev API |
| `inference/tool_visit.py` | 256 | Webpage content extraction via Jina |
| `inference/tool_python.py` | 144 | Python code execution in SandboxFusion |
| `inference/tool_scholar.py` | ~100 | Google Scholar search |
| `inference/file_tools/file_parser.py` | 579 | Multi-format document parsing |

### Evaluation
| File | Lines | Description |
|------|-------|-------------|
| `evaluation/evaluate_hle_official.py` | ~200 | HLE benchmark evaluation |
| `evaluation/evaluate_deepsearch_official.py` | ~150 | DeepSearch benchmark evaluation |

## Module Responsibilities

### `/inference` - Core Runtime
The main inference engine implementing:
- Multi-turn ReAct agent pattern
- Tool calling and execution
- Parallel worker management
- Token counting and context management

### `/Agent` - Training Research
Research modules for:
- Continual pretraining on agentic data
- Environment scaling methodologies
- Training pipelines

### `/WebAgent` - Agent Family
Family of specialized web agents:
- **WebDancer**: Native agentic search reasoning
- **WebSailor**: Super-human reasoning capabilities
- **WebWatcher**: Vision-language understanding
- **WebShaper**: Synthetic data generation
- **WebWalker**: Benchmarking web traversal

### `/evaluation` - Benchmarking
Evaluation scripts for:
- HLE (Humanity's Last Exam)
- DeepSearch benchmark
- Other agentic benchmarks (GAIA, FRAMES, etc.)

## File Naming Conventions

- `tool_*.py` - Tool implementations
- `*_agent.py` - Agent implementations
- `evaluate_*.py` - Evaluation scripts
- `run_*.py` - Execution scripts
- `README.md` - Documentation in each module

## Important Configuration Files

| File | Purpose |
|------|---------|
| `.env.example` | Environment variable template with API keys |
| `requirements.txt` | Python dependencies with pinned versions |
| `.gitignore` | Git ignore patterns |

---

*See [dependency-graph.md](dependency-graph.md) for module dependency visualization.*

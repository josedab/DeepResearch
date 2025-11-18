# Dependency Graph

**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Module Dependencies

### Core Inference Module

```mermaid
graph TB
    subgraph "Entry Point"
        RMR[run_multi_react.py]
    end

    subgraph "Core Agent"
        MRA[react_agent.py<br/>MultiTurnReactAgent]
        PR[prompt.py<br/>System Prompts]
    end

    subgraph "Tools"
        TS[tool_search.py<br/>Search]
        TV[tool_visit.py<br/>Visit]
        TSC[tool_scholar.py<br/>Scholar]
        TP[tool_python.py<br/>PythonInterpreter]
        TF[tool_file.py<br/>FileParser]
    end

    subgraph "File Processing"
        FP[file_parser.py]
        VA[video_analysis.py]
        IDP[idp.py]
    end

    RMR --> MRA
    MRA --> PR
    MRA --> TS
    MRA --> TV
    MRA --> TSC
    MRA --> TP
    MRA --> TF
    TF --> FP
    FP --> IDP
    FP --> VA
```

## External Service Dependencies

```mermaid
graph LR
    subgraph "DeepResearch System"
        AG[Agent]
    end

    subgraph "External APIs"
        SERP[Serper.dev<br/>Web Search]
        JINA[Jina.ai<br/>Web Reading]
        OAI[OpenAI-compatible<br/>Summarization]
        DS[Dashscope<br/>File Parsing]
        SF[SandboxFusion<br/>Code Execution]
    end

    subgraph "Model Serving"
        VLLM[vLLM Servers<br/>Ports 6001-6008]
    end

    AG --> SERP
    AG --> JINA
    AG --> OAI
    AG --> DS
    AG --> SF
    AG --> VLLM
```

## Python Package Dependencies

### Core ML/AI Stack
```
torch==2.7.1
├── transformers==4.56.1
├── vllm==0.10.1
├── xformers==0.0.31
└── triton==3.3.1
```

### Agent Framework
```
qwen-agent==0.0.26
└── openai==1.99.5
    └── httpx==0.28.1
```

### Data Processing
```
pandas==2.3.2
├── openpyxl==3.1.5
├── pdfplumber==0.11.7
└── python-pptx==1.0.2
```

### API & Services
```
fastapi==0.116.1
├── uvicorn==0.35.0
├── pydantic==2.11.9
└── starlette==0.47.3
```

### Alibaba Cloud Services
```
dashscope==1.24.4
├── alibabacloud-docmind-api20220711==1.4.11
└── modelscope==1.30.0
```

## Import Dependency Matrix

| Module | Imports From |
|--------|--------------|
| `run_multi_react.py` | `react_agent`, `json`, `concurrent.futures`, `tqdm` |
| `react_agent.py` | `qwen_agent`, `openai`, `transformers`, all `tool_*` modules |
| `tool_search.py` | `qwen_agent.tools`, `requests`, `http.client` |
| `tool_visit.py` | `qwen_agent.tools`, `openai`, `requests`, `tiktoken` |
| `tool_python.py` | `qwen_agent.tools`, `sandbox_fusion` |
| `file_parser.py` | `pandas`, `pdfplumber`, `docx`, `pptx`, `qwen_agent` |

## Critical Dependencies

### High-Risk Dependencies (Frequently Updated)
| Package | Version | Risk | Mitigation |
|---------|---------|------|------------|
| `transformers` | 4.56.1 | API changes | Pin version, test before upgrade |
| `vllm` | 0.10.1 | Breaking changes | Pin version, monitor releases |
| `openai` | 1.99.5 | API updates | Abstract behind interface |

### Alibaba Cloud Dependencies
| Package | Purpose | Alternative |
|---------|---------|-------------|
| `dashscope` | File parsing | Local parsers (pdfplumber, etc.) |
| `alibabacloud-docmind-api` | Document intelligence | Open source alternatives |
| `modelscope` | Model hosting | HuggingFace Hub |

### Potential Alternatives for Heavy Dependencies
| Current | Size | Alternative | Savings |
|---------|------|-------------|---------|
| `torch` | ~2GB | `torch-cpu` | CPU-only workloads |
| `opencv-python-headless` | 50MB | `pillow` | Basic image processing |
| `scipy` | 120MB | `numpy` | Many functions available |

## Circular Dependencies

No circular dependencies detected in core modules.

## Dependency Update Recommendations

### Safe to Update
- `requests`, `aiohttp` - Stable APIs
- `pandas`, `numpy` - Well-maintained
- `tqdm`, `click` - Utility packages

### Update with Caution
- `transformers` - Test thoroughly
- `vllm` - Breaking changes common
- `qwen-agent` - Core framework

### Pin Versions
- All ML packages (torch, transformers, vllm)
- All Alibaba Cloud packages
- Core dependencies (openai, fastapi)

---

*See [metrics-summary.md](metrics-summary.md) for code quality metrics.*

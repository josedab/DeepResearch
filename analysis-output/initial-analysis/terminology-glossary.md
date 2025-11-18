# Terminology Glossary

**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Core Concepts

### ReAct
**Definition**: Reasoning + Acting paradigm where the model alternates between reasoning about what to do and taking actions.

**In DeepResearch**: Implemented in `MultiTurnReactAgent` class. The agent thinks (in `<think>` tags), decides on tool calls, observes results, and iterates until an answer is found.

**Reference**: [Yao et al., 2022](https://arxiv.org/abs/2210.03629)

---

### Tool Calling
**Definition**: The ability of an LLM to invoke external functions/APIs to gather information or perform actions.

**In DeepResearch**: Five tools available - `search`, `visit`, `google_scholar`, `PythonInterpreter`, `parse_file`. Invoked via `<tool_call>` XML tags.

---

### Rollout
**Definition**: A single complete execution trajectory of the agent from question to answer.

**In DeepResearch**: Multiple rollouts (default: 3) are run per question for robustness. Controlled by `--roll_out_count` parameter.

---

### Mixture of Experts (MoE)
**Definition**: Neural network architecture where different "expert" sub-networks specialize in different inputs, with a gating mechanism to route inputs.

**In DeepResearch**: The 30.5B parameter model uses MoE with only 3.3B parameters activated per token, enabling efficient inference.

---

### vLLM
**Definition**: High-throughput LLM serving engine using PagedAttention for efficient memory management.

**In DeepResearch**: 8 vLLM servers run on ports 6001-6008, one per GPU, serving the DeepResearch model.

**Reference**: [Kwon et al., 2023](https://arxiv.org/abs/2309.06180)

---

## Tool-Specific Terms

### Serper
**Definition**: Third-party service providing Google Search API access.

**In DeepResearch**: Used by `tool_search.py` for web search queries. Requires `SERPER_KEY_ID` environment variable.

---

### Jina
**Definition**: AI service for reading and processing web content.

**In DeepResearch**: Used by `tool_visit.py` to fetch and parse webpage content. Requires `JINA_API_KEYS` environment variable.

---

### SandboxFusion
**Definition**: Secure sandbox environment for executing arbitrary code.

**In DeepResearch**: Used by `tool_python.py` to safely run Python code from the agent. Configured via `SANDBOX_FUSION_ENDPOINT`.

---

### IDP (Intelligent Document Processing)
**Definition**: Alibaba Cloud service for parsing complex documents.

**In DeepResearch**: Used by `file_parser.py` for advanced PDF, DOCX, PPTX parsing. Can be disabled with `USE_IDP=false`.

---

### Dashscope
**Definition**: Alibaba Cloud's AI model serving platform.

**In DeepResearch**: Used for file parsing and model access. Requires `DASHSCOPE_API_KEY`.

---

## Architectural Terms

### Planning Port
**Definition**: The network port of a vLLM server assigned to handle a specific query.

**In DeepResearch**: Round-robin assignment of ports 6001-6008 to balance load across GPUs.

---

### Token Limit
**Definition**: Maximum number of tokens allowed in conversation context.

**In DeepResearch**: 110K tokens (110 * 1024). When exceeded, agent is forced to provide a final answer.

---

### Presence Penalty
**Definition**: LLM parameter that penalizes repetition of tokens already in the context.

**In DeepResearch**: Default 1.1, helps avoid repetitive reasoning.

---

## Benchmarks

### HLE (Humanity's Last Exam)
**Definition**: Challenging benchmark of questions designed to be difficult even for experts.

**DeepResearch Score**: 31.5% Pass@1

---

### GAIA
**Definition**: General AI Assistant benchmark testing complex reasoning and tool use.

**DeepResearch Score**: 72.8%

---

### FRAMES
**Definition**: Benchmark for temporal reasoning and fact retrieval.

**DeepResearch Score**: 89.6%

---

### BrowseComp
**Definition**: Web browsing comprehension benchmark in English and Chinese.

**DeepResearch Score**: 40.0% (EN), 43.3% (ZH)

---

## Agent Family

### WebDancer
**Definition**: Agent for native agentic search with built-in reasoning. Published at NeurIPS 2025.

---

### WebSailor
**Definition**: Agent designed for super-human reasoning capabilities on complex questions.

---

### WebWatcher
**Definition**: Vision-language agent that can process both text and visual content.

---

### WebShaper
**Definition**: Framework for formalization-driven synthetic data generation.

---

### WebWalker
**Definition**: Benchmarking framework for LLM web traversal capabilities. Published at ACL 2025.

---

### AgentFounder
**Definition**: Research on continual pretraining for building foundation agent models.

---

### AgentScaler
**Definition**: Methodology for scaling agent capabilities through environment diversity.

---

## Code-Specific Terms

### `<think>` Tags
**Definition**: XML tags enclosing the agent's reasoning process.

**Usage**: Agent must output `<think>...</think>` before any action or answer.

---

### `<tool_call>` Tags
**Definition**: XML tags enclosing a JSON object specifying tool name and arguments.

**Format**:
```xml
<tool_call>
{"name": "search", "arguments": {"query": ["example query"]}}
</tool_call>
```

---

### `<tool_response>` Tags
**Definition**: XML tags enclosing the result returned by a tool.

**Format**:
```xml
<tool_response>
Search results here...
</tool_response>
```

---

### `<answer>` Tags
**Definition**: XML tags enclosing the final answer to the user's question.

**Format**:
```xml
<answer>
Final answer here.
</answer>
```

---

## Configuration Terms

### `MAX_LLM_CALL_PER_RUN`
**Definition**: Maximum number of LLM API calls allowed per query.

**Default**: 100

---

### `WEBCONTENT_MAXLENGTH`
**Definition**: Maximum character length for fetched webpage content.

**Default**: 150,000

---

### `VISIT_SERVER_TIMEOUT`
**Definition**: Timeout in seconds for webpage fetching.

**Default**: 200

---

## Abbreviations

| Abbreviation | Full Form |
|--------------|-----------|
| MoE | Mixture of Experts |
| ReAct | Reasoning + Acting |
| RAG | Retrieval-Augmented Generation |
| IDP | Intelligent Document Processing |
| vLLM | Virtual LLM (inference engine) |
| API | Application Programming Interface |
| LLM | Large Language Model |
| GPU | Graphics Processing Unit |
| CUDA | Compute Unified Device Architecture |

---

*For more detailed explanations, refer to the blog series in [../blog-series/](../blog-series/).*

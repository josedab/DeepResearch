# Understanding DeepResearch: Architecture and Core Concepts

**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## What You'll Learn

- The problem DeepResearch solves and its design philosophy
- High-level architecture and component relationships
- Key design decisions and their trade-offs
- How data flows through the system

## Introduction

Have you ever wished you could ask an AI to do deep research on a topic—not just surface-level answers, but actual investigation across multiple sources, with the ability to run code, read documents, and synthesize findings? That's exactly what Tongyi DeepResearch aims to provide.

In this first post, we'll explore the architecture of DeepResearch, a 30.5 billion parameter agentic AI system built by Alibaba's Tongyi Lab. We'll understand why certain design decisions were made and what trade-offs they involve.

## The Problem Domain

Traditional LLMs are good at generating text, but they struggle with tasks requiring:
- **Multi-step reasoning**: Following chains of thought across multiple sources
- **Tool use**: Searching the web, running code, parsing documents
- **Long-horizon planning**: Knowing when to dig deeper vs. when to conclude

DeepResearch addresses these challenges by implementing a **ReAct (Reasoning + Acting)** agent that can autonomously conduct research using various tools.

## High-Level Architecture

Let's start with a bird's-eye view of the system:

```mermaid
flowchart TB
    subgraph Input
        Q[User Query]
    end

    subgraph "Agent Core"
        SP[System Prompt]
        LLM[LLM via vLLM<br/>30.5B MoE Model]
        TC[Tool Caller]
        CM[Context Manager]
    end

    subgraph "Tool Ecosystem"
        S[Search<br/>Serper.dev]
        V[Visit<br/>Jina.ai]
        SC[Scholar<br/>Google Scholar]
        PY[Python<br/>SandboxFusion]
        FP[File Parser<br/>PDF, DOCX, etc.]
    end

    subgraph Output
        A[Final Answer]
    end

    Q --> SP
    SP --> LLM
    LLM --> TC
    TC --> S & V & SC & PY & FP
    S & V & SC & PY & FP --> CM
    CM --> LLM
    LLM --> A

    style LLM fill:#e1f5fe
    style TC fill:#fff3e0
```

The architecture follows a **single-agent loop** pattern where one agent iteratively reasons and acts until it has gathered enough information to answer.

## Core Components

### 1. The MultiTurnReactAgent

The heart of the system is the `MultiTurnReactAgent` class ([inference/react_agent.py:47](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L47)):

```python
class MultiTurnReactAgent(FnCallAgent):
    def __init__(self,
                 function_list: Optional[List[Union[str, Dict, BaseTool]]] = None,
                 llm: Optional[Union[Dict, BaseChatModel]] = None,
                 **kwargs):
        self.llm_generate_cfg = llm["generate_cfg"]
        self.llm_local_path = llm["model"]
```

This agent extends `FnCallAgent` from the Qwen Agent framework, inheriting base functionality for function calling while adding:
- Multi-turn conversation management
- Token counting and context limits
- Custom tool execution logic

### 2. Tool Ecosystem

Five tools provide the agent's capabilities:

| Tool | Purpose | Implementation |
|------|---------|----------------|
| `search` | Web search | Serper.dev API |
| `visit` | Read webpages | Jina.ai with summarization |
| `google_scholar` | Academic search | Google Scholar API |
| `PythonInterpreter` | Run code | SandboxFusion sandbox |
| `parse_file` | Parse documents | Local parsers + IDP |

Each tool follows the `BaseTool` interface from Qwen Agent:

```python
@register_tool('search', allow_overwrite=True)
class Search(BaseTool):
    name = "search"
    description = "Performs batched web searches..."
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Array of query strings."
            },
        },
        "required": ["query"],
    }
```

### 3. Parallel Inference Engine

For production use, `run_multi_react.py` manages parallel execution:

```python
with ThreadPoolExecutor(max_workers=args.max_workers) as executor:
    future_to_task = {
        executor.submit(
            test_agent._run,
            task,
            model
        ): task for task in tasks_to_run_all
    }
```

This enables processing multiple queries concurrently, with thread-safe result writing.

## Design Decisions and Trade-offs

### Decision 1: Single Agent vs. Multi-Agent

**Choice:** Single agent with multiple tools

**Alternative:** Multiple specialized agents (planner, researcher, synthesizer)

**Trade-offs:**
- **Simplicity** (+): Easier to debug and understand
- **Flexibility** (-): One model must handle all reasoning types
- **Context efficiency** (+): No inter-agent communication overhead

This choice makes sense for DeepResearch because the underlying 30B model is capable enough to handle diverse reasoning types without specialization.

### Decision 2: Tool Calling via XML Tags

**Choice:** Custom `<tool_call>` XML format

```xml
<tool_call>
{"name": "search", "arguments": {"query": ["example"]}}
</tool_call>
```

**Alternative:** OpenAI function calling JSON format

**Trade-offs:**
- **Compatibility** (-): Not standard OpenAI format
- **Flexibility** (+): Can include code blocks for Python tool
- **Parsing simplicity** (+): Easy to extract with string splitting

### Decision 3: Synchronous Tool Execution

**Choice:** Tools execute synchronously, one at a time

**Alternative:** Parallel tool execution

**Trade-offs:**
- **Simplicity** (+): Easier reasoning about state
- **Performance** (-): Multiple searches could run in parallel
- **Debugging** (+): Clear execution order

This is an area where improvement could yield significant performance gains (see [RFC-0006](../rfcs/RFC-0006-parallel-tool-execution.md)).

### Decision 4: Context Management via Token Counting

**Choice:** Count tokens and force answer when limit reached

```python
max_tokens = 110 * 1024
token_count = self.count_tokens(messages)

if token_count > max_tokens:
    messages[-1]['content'] = "You have now reached the maximum context length..."
```

**Trade-offs:**
- **Robustness** (+): Prevents out-of-memory errors
- **Answer quality** (-): May force premature answers
- **Transparency** (+): Clear when limits are hit

## Data Flow

Let's trace how a query flows through the system:

```mermaid
sequenceDiagram
    participant U as User
    participant R as run_multi_react.py
    participant A as MultiTurnReactAgent
    participant L as vLLM Server
    participant T as Tools

    U->>R: Submit query
    R->>A: Create task
    A->>L: System prompt + query
    L->>A: <think>...</think><tool_call>search</tool_call>
    A->>T: Execute search
    T->>A: Search results
    A->>L: Add tool_response to context
    L->>A: <think>...</think><tool_call>visit</tool_call>
    A->>T: Execute visit
    T->>A: Page content
    A->>L: Add tool_response to context
    L->>A: <think>...</think><answer>Final answer</answer>
    A->>R: Return result
    R->>U: Write to output file
```

### Key Flow Points

1. **System Prompt Injection** ([react_agent.py:132-135](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L132-L135)):
   ```python
   system_prompt = SYSTEM_PROMPT
   cur_date = today_date()
   system_prompt = system_prompt + str(cur_date)
   messages = [{"role": "system", "content": system_prompt},
               {"role": "user", "content": question}]
   ```

2. **Tool Detection** ([react_agent.py:159-176](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L159-L176)):
   ```python
   if '<tool_call>' in content and '</tool_call>' in content:
       tool_call = content.split('<tool_call>')[1].split('</tool_call>')[0]
       # ... execute tool
   ```

3. **Answer Detection** ([react_agent.py:180-182](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L180-L182)):
   ```python
   if '<answer>' in content and '</answer>' in content:
       termination = 'answer'
       break
   ```

## Error Handling Strategy

DeepResearch employs defensive error handling:

1. **Retry with exponential backoff** for API calls
2. **Graceful degradation** when tools fail
3. **Forced termination** when limits exceeded
4. **Structured error messages** for tool failures

Example retry logic ([react_agent.py:71-106](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L71-L106)):

```python
for attempt in range(max_tries):
    try:
        chat_response = client.chat.completions.create(...)
        if content and content.strip():
            return content.strip()
    except (APIError, APIConnectionError, APITimeoutError) as e:
        print(f"Error: Attempt {attempt + 1} failed...")

    sleep_time = base_sleep_time * (2 ** attempt) + random.uniform(0, 1)
    sleep_time = min(sleep_time, 30)
    time.sleep(sleep_time)
```

## Configuration Philosophy

DeepResearch uses environment variables for configuration, defined in `.env.example`:

```bash
# Model & Inference
MODEL_PATH=/path/to/model
TEMPERATURE=0.85
PRESENCE_PENALTY=1.1

# API Keys
SERPER_KEY_ID=your_key
JINA_API_KEYS=your_key
```

**Trade-offs:**
- **Simplicity** (+): Easy to understand and modify
- **Type safety** (-): No validation of values
- **Documentation** (-): Must read code to understand options

## Key Takeaways

1. **ReAct Pattern**: DeepResearch implements a classic ReAct loop with XML-based tool calling
2. **Modular Tools**: Each capability is encapsulated in a separate tool class
3. **Production-Ready**: Includes parallel execution, retry logic, and context management
4. **Trade-offs**: Prioritizes simplicity and robustness over performance optimization

## Next Steps

In the next post, we'll dive deep into the `MultiTurnReactAgent` class, examining exactly how it manages the reasoning loop, handles edge cases, and coordinates tool execution.

---

*Continue to [Blog 2: Deep Dive into the MultiTurnReactAgent](02-deep-dive-agent.md)*

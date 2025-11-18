# Patterns and Practices in DeepResearch

**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## What You'll Learn

- Design patterns employed throughout the codebase
- Code organization strategies
- Error handling patterns and resilience approaches
- Configuration and dependency management

## Introduction

Every codebase tells a story through its patterns. DeepResearch, as a production-grade agentic AI system, employs several well-known design patterns while adapting them for the unique challenges of LLM-based agents.

In this post, we'll identify these patterns, discuss why they were chosen, and evaluate their effectiveness.

## Design Patterns Identified

### 1. Strategy Pattern: Tool Execution

The tool system implements the Strategy pattern, where different tool implementations share a common interface.

**Interface** (from Qwen Agent's `BaseTool`):

```python
class BaseTool:
    name: str
    description: str
    parameters: dict

    def call(self, params: Union[str, dict], **kwargs) -> str:
        raise NotImplementedError
```

**Concrete Strategies**:

```python
# tool_search.py
@register_tool('search', allow_overwrite=True)
class Search(BaseTool):
    def call(self, params: Union[str, dict], **kwargs) -> str:
        # Search implementation

# tool_visit.py
@register_tool('visit', allow_overwrite=True)
class Visit(BaseTool):
    def call(self, params: Union[str, dict], **kwargs) -> str:
        # Visit implementation
```

**Benefits**:
- Easy to add new tools without modifying agent
- Each tool can have its own dependencies
- Tools can be tested independently

**Usage in Agent** ([react_agent.py:31-38](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L31-L38)):

```python
TOOL_CLASS = [
    FileParser(),
    Scholar(),
    Visit(),
    Search(),
    PythonInterpreter(),
]
TOOL_MAP = {tool.name: tool for tool in TOOL_CLASS}
```

### 2. Template Method Pattern: File Parsing

The `SingleFileParser` class uses Template Method for parsing different file types:

```python
class SingleFileParser(BaseTool):
    def __init__(self, cfg: Optional[Dict] = None):
        # Define parsing strategies
        self.parsers = {
            'pdf': parse_pdf,
            'docx': parse_word,
            'pptx': parse_ppt,
            'xlsx': parse_tabular_file,
            'csv': lambda p: parse_tabular_file(p, sep=','),
            # ...
        }

    def call(self, params: Union[str, dict], **kwargs) -> Union[str, list]:
        file_path = self._prepare_file(params['url'])
        # Template method calls appropriate parser
        return self._process_new_file(file_path)

    def _process_new_file(self, file_path: str):
        file_type = get_file_type(file_path)
        results = self.parsers[file_type](file_path)
        # Common post-processing
        self._cache_result(file_path, results)
        return results
```

**Benefits**:
- Common logic (caching, token counting) stays in one place
- Easy to add new file types
- Consistent error handling

### 3. Registry Pattern: Tool Registration

Qwen Agent uses a registry pattern for tool discovery:

```python
@register_tool('search', allow_overwrite=True)
class Search(BaseTool):
    ...
```

This decorator registers the tool in a global registry, allowing:
- Dynamic tool discovery
- Override of existing tools
- Centralized tool management

### 4. Builder Pattern: Message Construction

Messages are built incrementally:

```python
messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": question}
]

# In the loop
messages.append({"role": "assistant", "content": content.strip()})
messages.append({"role": "user", "content": result})
```

While simple, this approach lacks type safety. A builder would improve this:

```python
# Proposed improvement
class MessageBuilder:
    def __init__(self):
        self.messages = []

    def add_system(self, content: str) -> 'MessageBuilder':
        self.messages.append({"role": "system", "content": content})
        return self

    def add_user(self, content: str) -> 'MessageBuilder':
        self.messages.append({"role": "user", "content": content})
        return self

    def build(self) -> List[Dict]:
        return self.messages
```

## Code Organization

### Module Structure

```
inference/
├── react_agent.py      # Agent logic
├── run_multi_react.py  # Execution orchestration
├── prompt.py           # Prompts and schemas
├── tool_*.py           # Individual tools
└── file_tools/         # Complex file processing
```

**Observations**:
- Tools are separate files (good)
- File tools have their own directory (good)
- Some tools import from each other (could be improved)

### Separation of Concerns

| Concern | Location | Responsibility |
|---------|----------|----------------|
| Agent Logic | `react_agent.py` | Core reasoning loop |
| Orchestration | `run_multi_react.py` | Parallel execution |
| Configuration | `.env.example` | Environment settings |
| Prompts | `prompt.py` | LLM instructions |
| Tools | `tool_*.py` | External integrations |

This is a reasonable separation, though some concerns leak across boundaries.

## Error Handling Patterns

### 1. Retry with Exponential Backoff

Found in multiple places ([react_agent.py:70-106](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L70-L106)):

```python
base_sleep_time = 1
for attempt in range(max_tries):
    try:
        result = api_call()
        return result
    except Exception as e:
        if attempt < max_tries - 1:
            sleep_time = base_sleep_time * (2 ** attempt) + random.uniform(0, 1)
            sleep_time = min(sleep_time, 30)
            time.sleep(sleep_time)
```

**Pattern**: Cap at 30 seconds, add jitter to prevent thundering herd.

### 2. Graceful Degradation

When tools fail, provide helpful error messages:

```python
# tool_search.py:71
if i == 4:
    return f"Google search Timeout, return None, Please try again later."

# tool_visit.py:165
return "[visit] Failed to read page."
```

The agent can then decide to try a different approach.

### 3. Catch-All with Specific Handling

```python
try:
    tool_call = json5.loads(tool_call)
    tool_name = tool_call.get('name', '')
    tool_args = tool_call.get('arguments', {})
    result = self.custom_call_tool(tool_name, tool_args)
except:
    result = 'Error: Tool call is not a valid JSON...'
```

**Issue**: Bare `except` catches too much. Better:

```python
except (json.JSONDecodeError, KeyError) as e:
    result = f'Error: Invalid tool call format: {e}'
```

## Configuration Patterns

### Environment Variable Configuration

```python
SERPER_KEY = os.environ.get('SERPER_KEY_ID')
WEBCONTENT_MAXLENGTH = int(os.getenv("WEBCONTENT_MAXLENGTH", 150000))
MAX_LLM_CALL_PER_RUN = int(os.getenv('MAX_LLM_CALL_PER_RUN', 100))
```

**Pros**:
- Standard approach for containerized deployments
- Easy to change without code modification

**Cons**:
- No validation at startup
- Scattered throughout codebase
- No documentation of all options

### Proposed Improvement: Configuration Object

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class DeepResearchConfig:
    serper_key: str
    jina_api_keys: str
    model_path: str
    temperature: float = 0.85
    presence_penalty: float = 1.1
    max_llm_calls: int = 100
    max_tokens: int = 110 * 1024
    timeout_minutes: int = 150

    @classmethod
    def from_env(cls) -> 'DeepResearchConfig':
        return cls(
            serper_key=os.environ['SERPER_KEY_ID'],
            jina_api_keys=os.environ['JINA_API_KEYS'],
            # ...
        )
```

## Resilience Patterns

### 1. Timeout Enforcement

Multiple levels of timeout:
- Per-API call: 600 seconds
- Per-query: 150 minutes
- Per-tool execution: Varies by tool

### 2. Resource Limiting

```python
MAX_LLM_CALL_PER_RUN = 100  # Prevent infinite loops
max_tokens = 110 * 1024     # Prevent OOM
```

### 3. Thread Safety

```python
write_locks = {i: threading.Lock() for i in range(1, roll_out_count + 1)}

with write_locks[rollout_idx]:
    with open(output_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")
```

File writes are protected to prevent corruption in parallel execution.

## Anti-Patterns Identified

### 1. Bare Except Clauses

```python
except:
    result = 'Error: Tool call is not a valid JSON.'
```

This catches SystemExit, KeyboardInterrupt, etc. Always specify exception types.

### 2. Magic Numbers

```python
if time.time() - start_time > 150 * 60:  # Why 150?
max_tokens = 110 * 1024                   # Why 110?
```

These should be named constants with documentation.

### 3. Print Debugging

```python
print(f"Round {round}: {content}")
print(f"round: {round}, token count: {token_count}")
```

Production code should use structured logging.

### 4. Repeated Code

Similar retry logic appears in multiple tools. Should be extracted to a utility:

```python
def retry_with_backoff(func, max_retries=5, base_sleep=1):
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            sleep_time = min(base_sleep * (2 ** attempt), 30)
            time.sleep(sleep_time + random.uniform(0, 1))
```

## Testing Approach

**Current State**: No tests found.

**Recommended Approach**:

1. **Unit Tests** for tools:
   ```python
   def test_search_tool_formats_results():
       search = Search()
       results = search.call({"query": ["test"]})
       assert "Web Results" in results
   ```

2. **Integration Tests** for agent loop:
   ```python
   def test_agent_answers_simple_question():
       agent = MultiTurnReactAgent(...)
       result = agent._run({"item": {"question": "What is 2+2?"}}, model)
       assert "4" in result["prediction"]
   ```

3. **Mock External Services**:
   ```python
   @patch('tool_search.requests.get')
   def test_search_handles_timeout(mock_get):
       mock_get.side_effect = Timeout()
       search = Search()
       result = search.call({"query": ["test"]})
       assert "Timeout" in result
   ```

## Documentation Patterns

### Docstrings

Tools have good descriptions:

```python
description = "Perform Google web searches then returns a string of the top search results."
```

But methods lack docstrings. Example improvement:

```python
def call_server(self, msgs, planning_port, max_tries=10):
    """
    Send messages to vLLM server and get completion.

    Args:
        msgs: List of message dicts with role and content
        planning_port: Port number of the vLLM server (6001-6008)
        max_tries: Maximum retry attempts for transient failures

    Returns:
        String content of the model's response

    Raises:
        No exceptions raised; returns error message string on failure
    """
```

## Key Takeaways

1. **Strategy Pattern** works well for tools but could be formalized
2. **Error handling** is defensive but could be more specific
3. **Configuration** is scattered—needs centralization
4. **Testing** is absent—critical gap
5. **Logging** relies on print statements

## Recommended Improvements

1. Extract common patterns to utilities
2. Add type hints throughout
3. Create a configuration management system
4. Implement structured logging
5. Add comprehensive test suite

---

*Continue to [Blog 4: Extending and Integrating DeepResearch](04-extending-integrating.md)*

# RFC-0005: API Documentation

**Status:** Draft
**Author:** Analysis Team
**Created:** 2025-11-18
**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Summary

Create comprehensive API documentation for all tools, the agent interface, and configuration options using inline docstrings and auto-generated documentation.

## Motivation

DeepResearch lacks documentation for:
- Tool parameters and return values
- Agent API and expected inputs/outputs
- Configuration options
- Common usage patterns

This makes it difficult for new developers to use or contribute to the project.

## Detailed Design

### Docstring Standard

Use Google-style docstrings:

```python
def call_server(self, msgs: List[Dict], planning_port: int, max_tries: int = 10) -> str:
    """Send messages to vLLM server and get completion.

    Makes an API call to the vLLM server with retry logic and exponential
    backoff for transient failures.

    Args:
        msgs: List of message dictionaries with 'role' and 'content' keys.
            Example: [{"role": "user", "content": "Hello"}]
        planning_port: Port number of the vLLM server (6001-6008).
        max_tries: Maximum number of retry attempts for transient failures.

    Returns:
        The content of the model's response as a string.

    Raises:
        LLMConnectionError: If unable to connect after all retries.
        LLMTimeoutError: If request times out after all retries.

    Example:
        >>> agent = MultiTurnReactAgent(llm=config)
        >>> response = agent.call_server(
        ...     [{"role": "user", "content": "What is 2+2?"}],
        ...     planning_port=6001
        ... )
        >>> print(response)
        '<think>Simple math</think><answer>4</answer>'
    """
```

### Tool Documentation

```python
@register_tool('search', allow_overwrite=True)
class Search(BaseTool):
    """Perform web searches using the Serper.dev API.

    This tool queries Google Search and returns formatted results with
    titles, URLs, snippets, and dates.

    Attributes:
        name: Tool identifier for agent use.
        description: Human-readable description for the LLM.
        parameters: JSON schema defining expected input format.

    Configuration:
        Requires SERPER_KEY_ID environment variable.

    Example:
        >>> search = Search()
        >>> results = search.call({"query": ["Python tutorials"]})
        >>> print(results)
        'A Google search for "Python tutorials" found 10 results...'
    """

    name = "search"
    description = "Perform Google web searches and return top results."
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Search queries. Multiple queries are executed in sequence."
            }
        },
        "required": ["query"]
    }

    def call(self, params: Union[str, dict], **kwargs) -> str:
        """Execute search query.

        Args:
            params: Dictionary containing 'query' key with list of search strings.
                Example: {"query": ["best restaurants NYC", "food reviews"]}

        Returns:
            Formatted search results as markdown string.
            Each result includes: title, URL, date (if available), snippet.

        Raises:
            ToolValidationError: If params format is invalid.
            ToolTimeoutError: If search API times out.

        Note:
            - Chinese queries automatically use China locale
            - Maximum 10 results per query
            - Results are separated by "=======" for multiple queries
        """
```

### Agent Documentation

```python
class MultiTurnReactAgent(FnCallAgent):
    """ReAct agent for multi-turn information seeking.

    Implements a Reasoning + Acting loop where the model alternates between
    thinking about what to do and executing tools until an answer is found.

    The agent manages:
    - Multi-turn conversation context
    - Tool calling and result processing
    - Token limits and timeouts
    - Retry logic for API failures

    Attributes:
        llm_generate_cfg: LLM generation parameters (temperature, etc.)
        llm_local_path: Path to model for tokenizer loading
        model: Model name for API calls

    Configuration:
        Required environment variables:
        - MODEL_PATH: Path to model weights
        - API keys for tools (SERPER_KEY_ID, JINA_API_KEYS, etc.)

    Example:
        >>> from react_agent import MultiTurnReactAgent
        >>> llm_cfg = {
        ...     'model': '/path/to/model',
        ...     'generate_cfg': {'temperature': 0.85}
        ... }
        >>> agent = MultiTurnReactAgent(llm=llm_cfg)
        >>> result = agent._run(
        ...     {'item': {'question': 'What is Python?', 'answer': ''}},
        ...     model='deepresearch-30b'
        ... )
        >>> print(result['prediction'])

    See Also:
        - prompt.py: System prompt and tool definitions
        - run_multi_react.py: Parallel execution runner
    """

    def _run(self, data: dict, model: str, **kwargs) -> dict:
        """Process a single query through the ReAct loop.

        Args:
            data: Query data containing:
                - item.question: The user's question
                - item.answer: Expected answer (for evaluation)
                - planning_port: vLLM server port to use
            model: Model identifier for the LLM service

        Returns:
            Dictionary containing:
                - question: Original question
                - answer: Expected answer
                - messages: Full conversation history
                - prediction: Agent's final answer
                - termination: How the query ended ('answer', 'timeout', etc.)

        Raises:
            QueryTimeoutError: If query exceeds time limit
            QueryCallLimitError: If LLM call limit exceeded
        """
```

### Auto-generated Documentation

Using mkdocs with mkdocstrings:

```yaml
# mkdocs.yml
site_name: DeepResearch Documentation
theme:
  name: material

plugins:
  - search
  - mkdocstrings:
      handlers:
        python:
          paths: [inference]
          options:
            show_source: true
            show_root_heading: true

nav:
  - Home: index.md
  - Getting Started:
    - Installation: getting-started/installation.md
    - Quick Start: getting-started/quickstart.md
    - Configuration: getting-started/configuration.md
  - API Reference:
    - Agent: api/agent.md
    - Tools:
      - Search: api/tools/search.md
      - Visit: api/tools/visit.md
      - Python: api/tools/python.md
      - File Parser: api/tools/file-parser.md
  - Guides:
    - Creating Tools: guides/creating-tools.md
    - Deployment: guides/deployment.md
  - RFCs: rfcs/index.md
```

### API Reference Page

```markdown
<!-- docs/api/agent.md -->
# MultiTurnReactAgent

::: react_agent.MultiTurnReactAgent
    options:
      members:
        - __init__
        - _run
        - call_server
        - count_tokens
        - custom_call_tool
```

### Configuration Documentation

```markdown
<!-- docs/getting-started/configuration.md -->
# Configuration Reference

## Environment Variables

### Required

| Variable | Description | Example |
|----------|-------------|---------|
| `MODEL_PATH` | Path to model weights | `/models/deepresearch-30b` |
| `SERPER_KEY_ID` | Serper.dev API key | `your-api-key` |
| `JINA_API_KEYS` | Jina.ai API key | `your-api-key` |

### Optional

| Variable | Description | Default |
|----------|-------------|---------|
| `TEMPERATURE` | LLM sampling temperature | `0.85` |
| `MAX_LLM_CALL_PER_RUN` | Max LLM calls per query | `100` |
| `TIMEOUT_MINUTES` | Query timeout | `150` |

### Tool-specific

#### Search Tool
| Variable | Description | Default |
|----------|-------------|---------|
| `SERPER_KEY_ID` | API key for Serper.dev | Required |

#### Visit Tool
| Variable | Description | Default |
|----------|-------------|---------|
| `JINA_API_KEYS` | API key for Jina.ai | Required |
| `VISIT_SERVER_TIMEOUT` | Request timeout (seconds) | `200` |
```

### README Update

```markdown
## Documentation

Full documentation available at: https://deepresearch.readthedocs.io

Quick links:
- [Installation](https://deepresearch.readthedocs.io/getting-started/installation)
- [API Reference](https://deepresearch.readthedocs.io/api/agent)
- [Creating Custom Tools](https://deepresearch.readthedocs.io/guides/creating-tools)
```

## Implementation Plan

### Week 1
- [ ] Add docstrings to all public functions
- [ ] Set up mkdocs with mkdocstrings
- [ ] Write getting started guides

### Week 2
- [ ] Complete API reference pages
- [ ] Write tool creation guide
- [ ] Set up ReadTheDocs hosting

## Backwards Compatibility

No code changes, purely additive.

## Alternatives Considered

1. **Sphinx**: More complex setup
2. **Docusaurus**: JavaScript-based, less Python integration
3. **README only**: Not comprehensive enough

## Success Criteria

- [ ] All public functions documented
- [ ] Getting started guide works for new users
- [ ] API reference auto-generated
- [ ] Documentation site hosted

## Effort Estimation

**Total: 5 dev-days**
- Docstrings: 2 days
- Guides: 2 days
- Site setup: 1 day

---

*Good documentation enables adoption and contribution.*

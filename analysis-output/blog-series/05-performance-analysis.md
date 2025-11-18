# Performance Analysis and Optimization

**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## What You'll Learn

- Current performance characteristics of DeepResearch
- Identified bottlenecks and their impact
- Optimization opportunities with effort estimates
- Scaling strategies for production deployment

## Introduction

DeepResearch is designed for deep, multi-source research—a task that inherently takes time. But that doesn't mean we can't optimize. In this post, we'll analyze where time is spent, identify bottlenecks, and propose improvements.

## Current Performance Characteristics

### Resource Allocation

| Resource | Configuration | Purpose |
|----------|---------------|---------|
| vLLM Servers | 8 (ports 6001-6008) | One per GPU |
| Worker Threads | 30 (default) | Parallel query processing |
| Max Context | 110K tokens | Per conversation |
| Max Time | 150 minutes | Per query timeout |
| Max LLM Calls | 100 | Per query limit |

### Typical Query Execution

Based on code analysis, a typical query goes through:

1. **Initial setup**: ~100ms
2. **LLM inference** (per round): 5-30 seconds
3. **Tool execution**: 1-60 seconds depending on tool
4. **Token counting**: ~500ms per round

For a simple query (3 rounds), total time: ~30-60 seconds
For a complex query (20+ rounds), total time: 10-30 minutes

## Bottleneck Analysis

### Bottleneck 1: Token Counting

**Location**: [react_agent.py:112-118](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L112-L118)

```python
def count_tokens(self, messages):
    tokenizer = AutoTokenizer.from_pretrained(self.llm_local_path)
    full_prompt = tokenizer.apply_chat_template(messages, tokenize=False)
    tokens = tokenizer(full_prompt, return_tensors="pt")
    token_count = len(tokens["input_ids"][0])
    return token_count
```

**Problem**: Tokenizer is loaded from disk every call.

**Impact**: ~500ms per round × 20 rounds = 10 seconds wasted

**Solution**:

```python
class MultiTurnReactAgent(FnCallAgent):
    _tokenizer = None  # Class-level cache

    def count_tokens(self, messages):
        if self._tokenizer is None:
            self._tokenizer = AutoTokenizer.from_pretrained(self.llm_local_path)
        full_prompt = self._tokenizer.apply_chat_template(messages, tokenize=False)
        tokens = self._tokenizer(full_prompt, return_tensors="pt")
        return len(tokens["input_ids"][0])
```

**Estimated Improvement**: 95% reduction in token counting time

### Bottleneck 2: Sequential Tool Execution

**Location**: [react_agent.py:159-179](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L159-L179)

**Problem**: When the LLM could call multiple tools, they're executed sequentially.

**Current Flow**:
```
LLM → Tool 1 → Wait → Tool 2 → Wait → Tool 3 → Wait → LLM
```

**Improved Flow**:
```
LLM → [Tool 1, Tool 2, Tool 3] → Wait (parallel) → LLM
```

**Solution**: See [RFC-0006: Parallel Tool Execution](../rfcs/RFC-0006-parallel-tool-execution.md)

**Estimated Improvement**: 50-70% reduction in tool execution time for multi-tool calls

### Bottleneck 3: Web Request Overhead

**Location**: `tool_visit.py`, `tool_search.py`

**Problem**: Each request creates a new connection.

```python
response = requests.get(
    f"https://r.jina.ai/{url}",
    headers=headers,
    timeout=timeout
)
```

**Solution**: Use connection pooling with `requests.Session`:

```python
class Visit(BaseTool):
    def __init__(self, cfg=None):
        super().__init__(cfg)
        self.session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=10,
            pool_maxsize=10,
            max_retries=3
        )
        self.session.mount('https://', adapter)

    def call(self, params, **kwargs):
        response = self.session.get(url, headers=headers, timeout=timeout)
```

**Estimated Improvement**: 100-200ms per request (connection reuse)

### Bottleneck 4: Content Summarization

**Location**: [tool_visit.py:179-254](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/tool_visit.py#L179-L254)

**Problem**: Each webpage visit triggers an LLM summarization call.

```python
messages = [{"role":"user","content": EXTRACTOR_PROMPT.format(...)}]
raw = summary_page_func(messages, max_retries=max_retries)
```

**Impact**: Additional 2-5 seconds per visit

**Solutions**:
1. Cache summaries by URL hash
2. Use faster/smaller models for summarization
3. Skip summarization for short content

### Bottleneck 5: File Parsing

**Location**: [file_parser.py](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/file_tools/file_parser.py)

**Problem**: Large files loaded entirely into memory.

**Solution**: Stream processing for large files:

```python
def parse_pdf_streaming(pdf_path: str, chunk_size: int = 10):
    """Process PDF in chunks to limit memory usage."""
    import pdfplumber

    pdf = pdfplumber.open(pdf_path)
    total_pages = len(pdf.pages)

    for start in range(0, total_pages, chunk_size):
        end = min(start + chunk_size, total_pages)
        chunk_content = []

        for i in range(start, end):
            page = pdf.pages[i]
            chunk_content.append({
                'page_num': i + 1,
                'content': [{'text': page.extract_text()}]
            })

        yield chunk_content
```

## Performance Profiling

### Adding Instrumentation

```python
import time
from functools import wraps

def timed(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        elapsed = time.time() - start
        print(f"[PERF] {func.__name__}: {elapsed:.2f}s")
        return result
    return wrapper

class MultiTurnReactAgent(FnCallAgent):
    @timed
    def call_server(self, msgs, planning_port, max_tries=10):
        # ... existing code

    @timed
    def count_tokens(self, messages):
        # ... existing code

    @timed
    def custom_call_tool(self, tool_name, tool_args, **kwargs):
        # ... existing code
```

### Metrics to Track

| Metric | Description | Target |
|--------|-------------|--------|
| `llm_call_duration` | Time per LLM inference | <10s |
| `tool_execution_duration` | Time per tool call | <5s |
| `token_count_duration` | Time to count tokens | <100ms |
| `total_query_duration` | End-to-end query time | <5min |
| `rounds_per_query` | Number of reasoning rounds | <20 |

## Scaling Strategies

### Horizontal Scaling: More Workers

```python
# Current
max_workers = 30

# Scale based on available resources
max_workers = min(
    os.cpu_count() * 2,  # CPU bound
    available_memory_gb * 2,  # Memory bound
    num_gpus * 8  # GPU bound
)
```

### Vertical Scaling: Bigger vLLM Servers

```bash
# Use tensor parallelism for larger batch sizes
python -m vllm.entrypoints.openai.api_server \
    --model $MODEL_PATH \
    --tensor-parallel-size 2 \
    --max-num-batched-tokens 65536
```

### Caching Strategy

```python
import hashlib
from functools import lru_cache

class CachedSearch(Search):
    def __init__(self, cfg=None):
        super().__init__(cfg)
        self.cache = {}

    def call(self, params, **kwargs):
        cache_key = hashlib.md5(str(params).encode()).hexdigest()

        if cache_key in self.cache:
            return self.cache[cache_key]

        result = super().call(params, **kwargs)
        self.cache[cache_key] = result
        return result
```

### Load Balancing Improvements

Current round-robin is simplistic:

```python
planning_port = planning_ports[planning_rr_idx % len(planning_ports)]
```

Better approach—least connections:

```python
class LoadBalancer:
    def __init__(self, ports):
        self.ports = ports
        self.connections = {port: 0 for port in ports}
        self.lock = threading.Lock()

    def get_port(self):
        with self.lock:
            port = min(self.connections, key=self.connections.get)
            self.connections[port] += 1
            return port

    def release_port(self, port):
        with self.lock:
            self.connections[port] -= 1
```

## Benchmark Results (Estimated)

### Before Optimization

| Operation | Time | % of Total |
|-----------|------|------------|
| LLM Inference | 60% | - |
| Tool Execution | 25% | - |
| Token Counting | 8% | - |
| Setup/Teardown | 7% | - |

### After Proposed Optimizations

| Operation | Time | Improvement |
|-----------|------|-------------|
| LLM Inference | 60% | No change |
| Tool Execution | 15% | 40% faster |
| Token Counting | 1% | 87% faster |
| Setup/Teardown | 4% | 43% faster |

**Overall**: ~25-30% reduction in query time

## Production Deployment Considerations

### Memory Management

```python
# Monitor memory usage
import psutil

def check_memory():
    process = psutil.Process()
    memory_gb = process.memory_info().rss / 1024 / 1024 / 1024
    if memory_gb > 50:  # 50GB threshold
        logger.warning(f"High memory usage: {memory_gb:.1f}GB")
```

### GPU Utilization

```bash
# Monitor GPU during inference
nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv -l 1
```

### Request Queuing

```python
from queue import Queue
import threading

class RequestQueue:
    def __init__(self, max_size=1000):
        self.queue = Queue(maxsize=max_size)
        self.workers = []

    def submit(self, task):
        if self.queue.full():
            raise Exception("Queue full, try again later")
        self.queue.put(task)
```

## Optimization Priority Matrix

| Optimization | Effort | Impact | Priority |
|--------------|--------|--------|----------|
| Cache tokenizer | Low | Medium | High |
| Connection pooling | Low | Low | High |
| Parallel tool execution | Medium | High | High |
| Summary caching | Medium | Medium | Medium |
| Streaming file parsing | High | Medium | Medium |
| Load balancer upgrade | Medium | Low | Low |

## Key Takeaways

1. **Token counting** is an easy win—cache the tokenizer
2. **Tool execution** can be parallelized for significant gains
3. **Connection pooling** reduces latency for external APIs
4. **Caching** at multiple levels prevents redundant work
5. **Profiling** is essential before optimizing

## Next Steps

With performance understood, let's examine security considerations in our final post.

---

*Continue to [Blog 6: Security Considerations in DeepResearch](06-security-considerations.md)*

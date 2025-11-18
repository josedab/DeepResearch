# Visit Tool

Web page reading and summarization tool using Jina.ai.

## Overview

The Visit tool fetches web page content and uses an LLM to extract goal-relevant information.

## API Reference

::: tool_visit.Visit
    options:
      members:
        - call
        - call_server
        - jina_readpage
        - html_readpage_jina
        - readpage_jina
      show_root_heading: true
      show_source: true

## Usage Examples

### Basic Usage

```python
from tool_visit import Visit

visit = Visit()
result = visit.call({
    "url": "https://python.org",
    "goal": "Find Python installation instructions"
})
print(result)
```

### Multiple URLs

```python
result = visit.call({
    "url": [
        "https://python.org",
        "https://pypi.org"
    ],
    "goal": "Find package management information"
})
# Results separated by "======="
print(result)
```

## Configuration

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `JINA_API_KEYS` | Jina.ai API key | Yes | - |
| `API_KEY` | OpenAI-compatible API | Yes | - |
| `API_BASE` | API base URL | Yes | - |
| `SUMMARY_MODEL_NAME` | Summarization model | No | - |
| `VISIT_SERVER_TIMEOUT` | Timeout (seconds) | No | 200 |
| `WEBCONTENT_MAXLENGTH` | Max content length | No | 150000 |

### Getting API Keys

#### Jina.ai

1. Visit [jina.ai](https://jina.ai/)
2. Create an account
3. Navigate to API section
4. Generate and copy your key

## Response Format

```
The useful information in {url} for user goal {goal} as follows:

Evidence in page:
[Extracted relevant content from the page]

Summary:
[Concise summary of findings]
```

## Token Handling

Content is automatically:

1. Truncated to 95,000 tokens maximum
2. Further reduced (70% or 25,000 chars) if summarization fails
3. Processed with retry logic

## Error Handling

| Error | Cause | Solution |
|-------|-------|----------|
| `Failed to read page` | Page inaccessible | Retries 8 times |
| `Could not be processed` | Parse failure | Returns error message |
| Timeout (>15 min) | Multiple URLs | Skips remaining URLs |

## Retry Logic

- **Page fetching**: 8 attempts with Jina
- **Summarization**: 3 attempts with truncation
- **JSON parsing**: 2 additional attempts

## Performance Tips

1. Use specific goals for better extraction
2. Limit to 3-5 URLs per call
3. Avoid very large pages (>100K chars)

## See Also

- [Tools Overview](index.md)
- [Search Tool](search.md) - For finding URLs to visit

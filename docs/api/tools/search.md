# Search Tool

Web search tool using the Serper.dev API.

## Overview

The Search tool queries Google Search and returns formatted results with titles, URLs, snippets, and dates.

## API Reference

::: tool_search.Search
    options:
      members:
        - __init__
        - call
        - google_search_with_serp
        - search_with_serp
      show_root_heading: true
      show_source: true

## Usage Examples

### Basic Search

```python
from tool_search import Search

search = Search()
results = search.call({
    "query": ["Python tutorials for beginners"]
})
print(results)
```

### Multiple Queries

```python
results = search.call({
    "query": [
        "machine learning basics",
        "deep learning frameworks",
        "neural network architectures"
    ]
})
# Results separated by "======="
print(results)
```

### Chinese Language Search

```python
# Automatically uses China locale
results = search.call({
    "query": ["Python 教程"]
})
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `SERPER_KEY_ID` | Serper.dev API key | Yes |

### Getting an API Key

1. Visit [serper.dev](https://serper.dev/)
2. Create an account
3. Copy your API key from the dashboard
4. Set it in your `.env` file

## Response Format

```markdown
A Google search for 'query' found 10 results:

## Web Results

1. [Title](URL)
Date published: YYYY-MM-DD
Source: domain.com
Snippet text here...

2. [Title](URL)
...
```

## Locale Handling

The tool automatically detects Chinese characters and adjusts:

- **English queries**: US locale, English results
- **Chinese queries**: China locale, Chinese results

## Error Handling

| Error | Cause | Solution |
|-------|-------|----------|
| `Google search Timeout` | Network issues | Retry automatically (5 times) |
| `No results found` | Too specific query | Use more general terms |

## Rate Limits

Serper.dev has rate limits based on your plan. The tool:

- Retries up to 5 times on failure
- Returns timeout message after exhausting retries

## See Also

- [Tools Overview](index.md)
- [Visit Tool](visit.md) - For reading search results

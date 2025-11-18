# Configuration Reference

Complete reference for all configuration options in DeepResearch.

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `MODEL_PATH` | Path to model weights | `/models/deepresearch-30b` |
| `SERPER_KEY_ID` | Serper.dev API key for web search | `abc123...` |
| `JINA_API_KEYS` | Jina.ai API key for web reading | `jina_...` |
| `API_KEY` | OpenAI-compatible API key | `sk-...` |
| `API_BASE` | Base URL for summarization API | `https://api.openai.com/v1` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MAX_LLM_CALL_PER_RUN` | Maximum LLM calls per query | `100` |
| `VISIT_SERVER_TIMEOUT` | Web page fetch timeout (seconds) | `200` |
| `WEBCONTENT_MAXLENGTH` | Max web content length | `150000` |
| `SUMMARY_MODEL_NAME` | Model for summarization | `gpt-4` |
| `VISIT_SERVER_MAX_RETRIES` | Max retries for web visits | `1` |

### Tool-specific Variables

#### Search Tool

| Variable | Description | Required |
|----------|-------------|----------|
| `SERPER_KEY_ID` | API key for Serper.dev | Yes |

#### Visit Tool

| Variable | Description | Required |
|----------|-------------|----------|
| `JINA_API_KEYS` | API key for Jina.ai | Yes |
| `API_KEY` | API key for summarization | Yes |
| `API_BASE` | Base URL for summarization | Yes |
| `VISIT_SERVER_TIMEOUT` | Request timeout (seconds) | No (default: 200) |

#### Python Interpreter

| Variable | Description | Required |
|----------|-------------|----------|
| `SANDBOX_FUSION_ENDPOINT` | Comma-separated list of sandbox URLs | Yes |

#### File Parser

| Variable | Description | Required |
|----------|-------------|----------|
| `DASHSCOPE_API_KEY` | DashScope API key for IDP | For IDP parsing |

## LLM Generation Config

Configure generation parameters in your code:

```python
llm_cfg = {
    'model': '/path/to/model',
    'generate_cfg': {
        'temperature': 0.85,      # Sampling temperature (0.0-1.0)
        'top_p': 0.95,            # Nucleus sampling
        'presence_penalty': 1.1,  # Penalty for repetition
        'max_tokens': 10000       # Max output tokens
    }
}
```

### Generation Parameters

| Parameter | Description | Default | Range |
|-----------|-------------|---------|-------|
| `temperature` | Controls randomness | `0.85` | 0.0-1.0 |
| `top_p` | Nucleus sampling threshold | `0.95` | 0.0-1.0 |
| `presence_penalty` | Repetition penalty | `1.1` | -2.0-2.0 |
| `max_tokens` | Maximum output tokens | `10000` | 1-128000 |

## Agent Configuration

### Token Limits

- **Max Context**: 110,000 tokens
- **Max Output**: 10,000 tokens per call

### Timeout Settings

- **Query Timeout**: 150 minutes
- **Per-call Timeout**: 600 seconds

### Retry Configuration

| Operation | Max Retries | Backoff |
|-----------|-------------|---------|
| LLM calls | 10 | Exponential (1s base) |
| Web search | 5 | Linear |
| Web visits | 3 | Fixed 0.5s |
| Python execution | 8 | None |

## File Organization

```
project_root/
├── eval_data/
│   ├── my_questions.jsonl    # Evaluation data
│   └── file_corpus/          # Referenced documents
├── outputs/                   # Results directory
├── log/                      # Visit tool logs
└── .env                      # Environment variables
```

## Data Format

### Input Format (JSONL)

```json
{"question": "Your question here", "answer": "Expected answer (optional)"}
```

### Input Format (JSON)

```json
[
  {"question": "Question 1", "answer": ""},
  {"question": "Question 2", "answer": ""}
]
```

### Output Format

```json
{
  "question": "Original question",
  "answer": "Expected answer",
  "messages": [...],
  "prediction": "Agent's answer",
  "termination": "answer"
}
```

## Performance Tuning

### For Speed

- Lower `MAX_LLM_CALL_PER_RUN` (e.g., 50)
- Reduce `VISIT_SERVER_TIMEOUT` (e.g., 100)
- Use fewer sandbox endpoints

### For Quality

- Increase `MAX_LLM_CALL_PER_RUN` (e.g., 150)
- Use lower temperature (e.g., 0.7)
- Increase context limits

### For Cost

- Use OpenRouter with pay-per-token
- Limit web visits per query
- Use smaller summarization models

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| `vllm server error` | Check server is running on correct port |
| `Search timeout` | Verify SERPER_KEY_ID is valid |
| `Empty summary` | Check API_KEY and API_BASE |
| `Sandbox error` | Verify SANDBOX_FUSION_ENDPOINT |

### Debug Mode

Enable verbose logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

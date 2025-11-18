# Deployment Guide

This guide covers deploying DeepResearch in production environments.

## Deployment Options

### 1. Local GPU Deployment

Best for: Development, testing, small-scale production

Requirements:
- GPU with 24GB+ VRAM
- CUDA 11.8+
- Python 3.10

### 2. Cloud GPU (OpenRouter)

Best for: No-GPU setups, pay-per-use

Requirements:
- OpenRouter API key
- Internet connection

### 3. Distributed vLLM

Best for: High throughput, production

Requirements:
- Multiple GPUs
- vLLM server setup

## Local Deployment

### 1. Set Up vLLM Server

```bash
# Install vLLM
pip install vllm

# Start the server
python -m vllm.entrypoints.openai.api_server \
    --model /path/to/Tongyi-DeepResearch-30B-A3B \
    --port 6001 \
    --tensor-parallel-size 1
```

### 2. Configure Environment

```bash
export MODEL_PATH=/path/to/model
export SERPER_KEY_ID=your-key
export JINA_API_KEYS=your-key
# ... other variables
```

### 3. Run Inference

```bash
bash run_react_infer.sh
```

## OpenRouter Deployment

### 1. Get API Key

1. Sign up at [openrouter.ai](https://openrouter.ai/)
2. Add credits
3. Copy your API key

### 2. Modify react_agent.py

```python
def call_server(self, msgs, planning_port, max_tries=10):
    openai_api_key = "your-openrouter-api-key"
    openai_api_base = "https://openrouter.ai/api/v1"

    client = OpenAI(
        api_key=openai_api_key,
        base_url=openai_api_base,
        timeout=600.0,
    )

    # Use the model name
    chat_response = client.chat.completions.create(
        model="alibaba/tongyi-deepresearch-30b-a3b",
        messages=msgs,
        ...
    )
```

### 3. Handle Reasoning Content

Uncomment lines 87-88 in `react_agent.py`:

```python
reasoning_content = "<think>\n" + chat_response.choices[0].message.reasoning.strip() + "\n</think>"
content = reasoning_content + content
```

## Distributed Deployment

### Multi-GPU vLLM

```bash
# 4-GPU deployment
python -m vllm.entrypoints.openai.api_server \
    --model /path/to/model \
    --port 6001 \
    --tensor-parallel-size 4
```

### Load Balancing

Run multiple servers and configure endpoints:

```bash
# Server 1
python -m vllm.entrypoints.openai.api_server --port 6001 ...
# Server 2
python -m vllm.entrypoints.openai.api_server --port 6002 ...
```

## Docker Deployment

### Dockerfile

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy code
COPY . .

# Set environment variables
ENV MODEL_PATH=/models/deepresearch
ENV MAX_LLM_CALL_PER_RUN=100

CMD ["python", "inference/run_multi_react.py"]
```

### Docker Compose

```yaml
version: '3.8'
services:
  inference:
    build: .
    environment:
      - SERPER_KEY_ID=${SERPER_KEY_ID}
      - JINA_API_KEYS=${JINA_API_KEYS}
      - MODEL_PATH=/models
    volumes:
      - ./models:/models
      - ./outputs:/app/outputs
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
```

## Production Considerations

### Scaling

- **Horizontal**: Multiple inference workers
- **Vertical**: Larger GPUs or tensor parallelism

### Monitoring

```python
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Error Recovery

- Implement health checks
- Set up automatic restarts
- Log all errors

### Security

- Never commit API keys
- Use environment variables
- Restrict network access

### Cost Optimization

| Strategy | Description |
|----------|-------------|
| Caching | Cache search results |
| Batching | Process multiple queries together |
| Timeouts | Set reasonable limits |
| Model selection | Use smaller models for summarization |

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| OOM errors | Reduce batch size or use tensor parallelism |
| Slow inference | Check GPU utilization, increase vLLM workers |
| API timeouts | Increase timeout values |
| Connection refused | Check vLLM server is running |

### Health Check Script

```python
import requests

def check_vllm_health(port=6001):
    try:
        response = requests.get(f"http://localhost:{port}/health")
        return response.status_code == 200
    except:
        return False

def check_tools():
    from tool_search import Search
    from tool_visit import Visit

    try:
        Search()
        Visit()
        return True
    except Exception as e:
        print(f"Tool initialization error: {e}")
        return False
```

## See Also

- [Configuration Reference](../getting-started/configuration.md)
- [Quick Start](../getting-started/quickstart.md)

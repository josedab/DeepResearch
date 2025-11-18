# Installation

This guide covers how to install and set up DeepResearch for local development and inference.

## Prerequisites

- Python 3.10.0 (recommended)
- CUDA-capable GPU (for local model inference)
- API keys for external services

## Environment Setup

### 1. Create Virtual Environment

Using conda (recommended):

```bash
conda create -n react_infer_env python=3.10.0
conda activate react_infer_env
```

Using virtualenv:

```bash
python -m venv react_infer_env
source react_infer_env/bin/activate  # Linux/Mac
# or
react_infer_env\Scripts\activate  # Windows
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and fill in your API keys:

```bash
# Required
SERPER_KEY_ID=your-serper-api-key
JINA_API_KEYS=your-jina-api-key
API_KEY=your-openai-compatible-key
API_BASE=https://api.openai.com/v1
MODEL_PATH=/path/to/model

# Optional
SANDBOX_FUSION_ENDPOINT=http://localhost:8080
DASHSCOPE_API_KEY=your-dashscope-key
```

## Getting API Keys

### Serper.dev (Web Search)

1. Go to [serper.dev](https://serper.dev/)
2. Sign up for an account
3. Get your API key from the dashboard

### Jina.ai (Web Reading)

1. Go to [jina.ai](https://jina.ai/)
2. Create an account
3. Navigate to API keys section

### SandboxFusion (Python Execution)

See [SandboxFusion](https://github.com/bytedance/SandboxFusion) for setup instructions.

## Model Download

Download the model from HuggingFace or ModelScope:

| Source | Link |
|--------|------|
| HuggingFace | [Alibaba-NLP/Tongyi-DeepResearch-30B-A3B](https://huggingface.co/Alibaba-NLP/Tongyi-DeepResearch-30B-A3B) |
| ModelScope | [iic/Tongyi-DeepResearch-30B-A3B](https://modelscope.cn/models/iic/Tongyi-DeepResearch-30B-A3B) |

## Verification

Verify your installation:

```python
from react_agent import MultiTurnReactAgent

# Should import without errors
print("Installation successful!")
```

## Next Steps

- [Quick Start Guide](quickstart.md) - Run your first query
- [Configuration Reference](configuration.md) - Detailed configuration options

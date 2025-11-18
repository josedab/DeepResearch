# Quick Start

This guide will help you run your first query with DeepResearch.

## Prerequisites

Make sure you have completed the [Installation](installation.md) guide.

## Running Inference

### 1. Prepare Your Data

Create a JSONL file with your questions:

```json
{"question": "What are the key features of Python 3.12?", "answer": ""}
{"question": "Explain the transformer architecture", "answer": ""}
```

Save as `eval_data/my_questions.jsonl`.

### 2. Configure the Script

Edit `run_react_infer.sh`:

```bash
export MODEL_PATH=/path/to/Tongyi-DeepResearch-30B-A3B
export DATASET=eval_data/my_questions.jsonl
export OUTPUT_PATH=./outputs
```

### 3. Run Inference

```bash
bash run_react_infer.sh
```

## Using the Python API

You can also use DeepResearch programmatically:

```python
from react_agent import MultiTurnReactAgent

# Configure the agent
llm_cfg = {
    'model': '/path/to/model',
    'generate_cfg': {
        'temperature': 0.85,
        'top_p': 0.95
    }
}

# Create agent
agent = MultiTurnReactAgent(llm=llm_cfg)

# Prepare query data
data = {
    'item': {
        'question': 'What is quantum computing?',
        'answer': ''  # For evaluation
    },
    'planning_port': 6001  # vLLM server port
}

# Run the agent
result = agent._run(data, model='deepresearch-30b')

# Access results
print(f"Prediction: {result['prediction']}")
print(f"Termination: {result['termination']}")
```

## Using Tools Directly

### Search Tool

```python
from tool_search import Search

search = Search()
results = search.call({
    "query": ["Python machine learning libraries"]
})
print(results)
```

### Visit Tool

```python
from tool_visit import Visit

visit = Visit()
summary = visit.call({
    "url": "https://python.org",
    "goal": "Find installation instructions"
})
print(summary)
```

### Python Interpreter

```python
from tool_python import PythonInterpreter

interpreter = PythonInterpreter()
result = interpreter.call("""
import math
print(f"Pi: {math.pi}")
print(f"E: {math.e}")
""")
print(result)
```

## Understanding the Output

The agent returns a dictionary with:

| Key | Description |
|-----|-------------|
| `question` | Original question |
| `answer` | Expected answer (for evaluation) |
| `messages` | Full conversation history |
| `prediction` | Agent's final answer |
| `termination` | How the query ended |

### Termination States

- `answer`: Successfully found an answer
- `timeout`: Query exceeded time limit
- `exceed available llm calls`: Hit LLM call limit
- `token limit reached`: Context window full

## Using OpenRouter

For cloud-based inference without GPUs:

1. Get an API key from [OpenRouter](https://openrouter.ai/)
2. Modify `react_agent.py`:

```python
def call_server(self, msgs, planning_port, max_tries=10):
    # Change these lines
    openai_api_key = "your-openrouter-key"
    openai_api_base = "https://openrouter.ai/api/v1"
    self.model = "alibaba/tongyi-deepresearch-30b-a3b"
```

## Next Steps

- [Configuration Reference](configuration.md) - Fine-tune your setup
- [Creating Custom Tools](../guides/creating-tools.md) - Extend functionality
- [API Reference](../api/agent.md) - Detailed API documentation

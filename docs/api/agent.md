# MultiTurnReactAgent

The main agent class for multi-turn information seeking using the ReAct paradigm.

## Overview

`MultiTurnReactAgent` implements a Reasoning + Acting loop where the model alternates between thinking about what to do and executing tools until an answer is found.

## API Reference

::: react_agent.MultiTurnReactAgent
    options:
      members:
        - __init__
        - _run
        - call_server
        - count_tokens
        - custom_call_tool
        - sanity_check_output
      show_root_heading: true
      show_source: true

## Usage Examples

### Basic Usage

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
        'question': 'What is machine learning?',
        'answer': ''
    },
    'planning_port': 6001
}

# Run the agent
result = agent._run(data, model='deepresearch-30b')
print(result['prediction'])
```

### Batch Processing

```python
import json
from react_agent import MultiTurnReactAgent

agent = MultiTurnReactAgent(llm=llm_cfg)

# Load questions
with open('questions.jsonl', 'r') as f:
    questions = [json.loads(line) for line in f]

# Process each question
results = []
for q in questions:
    data = {
        'item': q,
        'planning_port': 6001
    }
    result = agent._run(data, model='deepresearch-30b')
    results.append(result)

# Save results
with open('results.jsonl', 'w') as f:
    for r in results:
        f.write(json.dumps(r) + '\n')
```

### Custom Tool Calling

```python
# Call a specific tool
result = agent.custom_call_tool(
    'search',
    {'query': ['Python best practices']}
)
print(result)
```

## Architecture

The agent follows this flow:

1. **Initialize**: Set up LLM configuration and tokenizer
2. **Receive Query**: Parse question from input data
3. **ReAct Loop**:
   - Call LLM to think and decide on action
   - Parse tool calls from response
   - Execute tools and get results
   - Add results to context
   - Repeat until answer found or limit reached
4. **Return Result**: Package final answer and metadata

## Termination Conditions

The agent stops when:

- Answer is found (`<answer>` tag detected)
- Time limit exceeded (150 minutes)
- LLM call limit reached (`MAX_LLM_CALL_PER_RUN`)
- Token limit exceeded (110K tokens)

## Error Handling

The agent handles various error conditions:

- **API Errors**: Retries with exponential backoff
- **Tool Errors**: Returns error message to LLM
- **Timeout**: Forces answer generation
- **Token Overflow**: Truncates context and requests final answer

## See Also

- [Search Tool](tools/search.md)
- [Visit Tool](tools/visit.md)
- [Python Interpreter](tools/python.md)
- [File Parser](tools/file-parser.md)

# Deep Dive: The MultiTurnReactAgent

**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## What You'll Learn

- How the ReAct loop is implemented step-by-step
- The mechanics of tool calling and response handling
- Context management and token limit enforcement
- Error handling strategies and retry logic

## Introduction

In our previous post, we explored the high-level architecture of DeepResearch. Now, let's roll up our sleeves and examine the core component: the `MultiTurnReactAgent`. This is where the magic happens—where reasoning meets action.

We'll walk through the code line by line, understanding how the agent:
- Manages multi-turn conversations
- Decides when to call tools vs. provide answers
- Handles the inevitable failures of real-world systems

## The Agent Class Structure

The `MultiTurnReactAgent` lives in [inference/react_agent.py](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py) and extends `FnCallAgent` from Qwen Agent:

```python
class MultiTurnReactAgent(FnCallAgent):
    def __init__(self,
                 function_list: Optional[List[Union[str, Dict, BaseTool]]] = None,
                 llm: Optional[Union[Dict, BaseChatModel]] = None,
                 **kwargs):
        self.llm_generate_cfg = llm["generate_cfg"]
        self.llm_local_path = llm["model"]
```

Notice what's happening here:
- We store the LLM configuration but don't initialize the parent class's LLM
- Instead, we use direct API calls to vLLM servers

This gives us more control over the inference process at the cost of some abstraction.

## The ReAct Loop: Where It All Happens

The `_run` method ([react_agent.py:120-226](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L120-L226)) implements the core ReAct loop. Let's break it down:

### Step 1: Initialize the Conversation

```python
def _run(self, data: str, model: str, **kwargs) -> List[List[Message]]:
    self.model = model
    try:
        question = data['item']['question']
    except:
        raw_msg = data['item']['messages'][1]["content"]
        question = raw_msg.split("User:")[1].strip() if "User:" in raw_msg else raw_msg

    start_time = time.time()
    planning_port = data['planning_port']
    answer = data['item']['answer']
```

The agent extracts the question, records the start time (for timeout enforcement), and gets the assigned vLLM port.

### Step 2: Build System Message

```python
system_prompt = SYSTEM_PROMPT
cur_date = today_date()
system_prompt = system_prompt + str(cur_date)
messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": question}
]
```

The system prompt (defined in [prompt.py](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/prompt.py)) includes:
- Agent role definition
- Tool descriptions in JSON schema format
- Instructions for using `<tool_call>` and `<answer>` tags

### Step 3: The Main Loop

```python
num_llm_calls_available = MAX_LLM_CALL_PER_RUN
round = 0
while num_llm_calls_available > 0:
    # Check timeout (150 minutes)
    if time.time() - start_time > 150 * 60:
        prediction = 'No answer found after 2h30mins'
        # ... return timeout result

    round += 1
    num_llm_calls_available -= 1
    content = self.call_server(messages, planning_port)
```

Three termination conditions:
1. **Time limit**: 150 minutes per query
2. **Call limit**: 100 LLM calls per query
3. **Answer found**: `<answer>` tags detected

### Step 4: Tool Call Detection and Execution

This is the heart of the ReAct pattern:

```python
if '<tool_call>' in content and '</tool_call>' in content:
    tool_call = content.split('<tool_call>')[1].split('</tool_call>')[0]
    try:
        if "python" in tool_call.lower():
            # Special handling for Python code
            code_raw = content.split('<tool_call>')[1].split('</tool_call>')[0]
                      .split('<code>')[1].split('</code>')[0].strip()
            result = TOOL_MAP['PythonInterpreter'].call(code_raw)
        else:
            tool_call = json5.loads(tool_call)
            tool_name = tool_call.get('name', '')
            tool_args = tool_call.get('arguments', {})
            result = self.custom_call_tool(tool_name, tool_args)
    except:
        result = 'Error: Tool call is not a valid JSON...'

    result = "<tool_response>\n" + result + "\n</tool_response>"
    messages.append({"role": "user", "content": result})
```

Notice the Python tool gets special treatment because it uses `<code>` tags rather than JSON arguments.

### Step 5: Token Limit Management

```python
max_tokens = 110 * 1024
token_count = self.count_tokens(messages)

if token_count > max_tokens:
    messages[-1]['content'] = "You have now reached the maximum context length..."
    content = self.call_server(messages, planning_port)
    messages.append({"role": "assistant", "content": content.strip()})
```

When the context gets too long, the agent is instructed to stop and provide its best answer.

## The LLM Server Call

The `call_server` method ([react_agent.py:59-110](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L59-L110)) handles communication with vLLM:

```python
def call_server(self, msgs, planning_port, max_tries=10):
    openai_api_key = "EMPTY"
    openai_api_base = f"http://127.0.0.1:{planning_port}/v1"

    client = OpenAI(
        api_key=openai_api_key,
        base_url=openai_api_base,
        timeout=600.0,
    )

    base_sleep_time = 1
    for attempt in range(max_tries):
        try:
            chat_response = client.chat.completions.create(
                model=self.model,
                messages=msgs,
                stop=["\n<tool_response>", "<tool_response>"],
                temperature=self.llm_generate_cfg.get('temperature', 0.6),
                top_p=self.llm_generate_cfg.get('top_p', 0.95),
                logprobs=True,
                max_tokens=10000,
                presence_penalty=self.llm_generate_cfg.get('presence_penalty', 1.1)
            )
```

Key configuration points:
- **Stop sequences**: Prevents model from generating fake tool responses
- **Temperature 0.6**: Moderate creativity
- **Presence penalty 1.1**: Reduces repetition
- **Max tokens 10000**: Per-generation limit

### Retry Logic

```python
except (APIError, APIConnectionError, APITimeoutError) as e:
    print(f"Error: Attempt {attempt + 1} failed...")

if attempt < max_tries - 1:
    sleep_time = base_sleep_time * (2 ** attempt) + random.uniform(0, 1)
    sleep_time = min(sleep_time, 30)
    time.sleep(sleep_time)
```

Exponential backoff with jitter—a standard pattern for resilient distributed systems.

## Token Counting

```python
def count_tokens(self, messages):
    tokenizer = AutoTokenizer.from_pretrained(self.llm_local_path)
    full_prompt = tokenizer.apply_chat_template(messages, tokenize=False)
    tokens = tokenizer(full_prompt, return_tensors="pt")
    token_count = len(tokens["input_ids"][0])
    return token_count
```

This is called every round to check context length. **Performance note**: Loading the tokenizer repeatedly is inefficient—this could be cached.

## Custom Tool Execution

The `custom_call_tool` method ([react_agent.py:228-247](https://github.com/Alibaba-NLP/DeepResearch/blob/d4ace7f898bdb1349ea34df1585bd271bea3ab92/inference/react_agent.py#L228-L247)) routes tool calls:

```python
def custom_call_tool(self, tool_name: str, tool_args: dict, **kwargs):
    if tool_name in TOOL_MAP:
        tool_args["params"] = tool_args
        if "python" in tool_name.lower():
            result = TOOL_MAP['PythonInterpreter'].call(tool_args)
        elif tool_name == "parse_file":
            params = {"files": tool_args["files"]}
            raw_result = asyncio.run(
                TOOL_MAP[tool_name].call(params, file_root_path="./eval_data/file_corpus")
            )
            result = raw_result
        else:
            raw_result = TOOL_MAP[tool_name].call(tool_args, **kwargs)
            result = raw_result
        return result
    else:
        return f"Error: Tool {tool_name} not found"
```

Notice the file parser uses `asyncio.run()` inside a synchronous context—this works but isn't ideal.

## A Complete Execution Trace

Let's trace through a sample query:

```
User: What year was the Eiffel Tower built?

Round 1:
  LLM Response:
    <think>I need to search for information about the Eiffel Tower's construction.</think>
    <tool_call>
    {"name": "search", "arguments": {"query": ["Eiffel Tower construction year"]}}
    </tool_call>

  Tool Execution: Search returns results about Eiffel Tower

Round 2:
  LLM Response:
    <think>The search results indicate the Eiffel Tower was built in 1887-1889.
    I should verify this with a specific source.</think>
    <tool_call>
    {"name": "visit", "arguments": {
      "url": ["https://www.toureiffel.paris/en/the-monument/history"],
      "goal": "Find the exact year the Eiffel Tower was completed"
    }}
    </tool_call>

  Tool Execution: Visit returns page content about tower history

Round 3:
  LLM Response:
    <think>The official website confirms the Eiffel Tower was completed in 1889
    for the World's Fair. I have enough information to answer.</think>
    <answer>
    The Eiffel Tower was built between 1887 and 1889, with construction
    completed on March 31, 1889. It was built for the 1889 World's Fair
    in Paris to commemorate the centennial of the French Revolution.
    </answer>

Termination: answer
```

## Understanding the Message Format

Messages accumulate in this structure:

```python
[
    {"role": "system", "content": "You are a deep research assistant..."},
    {"role": "user", "content": "What year was the Eiffel Tower built?"},
    {"role": "assistant", "content": "<think>...</think><tool_call>...</tool_call>"},
    {"role": "user", "content": "<tool_response>Search results...</tool_response>"},
    {"role": "assistant", "content": "<think>...</think><tool_call>...</tool_call>"},
    {"role": "user", "content": "<tool_response>Page content...</tool_response>"},
    {"role": "assistant", "content": "<think>...</think><answer>1889</answer>"}
]
```

Tool responses are added as "user" messages, which is unconventional but allows the model to process them naturally.

## Edge Case Handling

### Invalid Tool Calls

```python
except:
    result = 'Error: Tool call is not a valid JSON. Tool call must contain a valid "name" and "arguments" field.'
```

### Missing Answer Format

```python
if '<answer>' not in content:
    prediction = messages[-1]['content']
    termination = 'format error: generate an answer as token limit reached'
```

### Tool Not Found

```python
return f"Error: Tool {tool_name} not found"
```

## Sanity Check

```python
def sanity_check_output(self, content):
    return "<think>" in content and "</think>" in content
```

This validates that the model is following the expected format. Currently it's defined but not used in the main loop—an oversight that could improve robustness.

## Visualization: Agent State Machine

```mermaid
stateDiagram-v2
    [*] --> Reasoning: Start

    Reasoning --> ToolCall: Tool needed
    Reasoning --> Answer: Ready to answer

    ToolCall --> WaitingForResult
    WaitingForResult --> Reasoning: Got result

    Answer --> [*]: Done

    Reasoning --> ForcedAnswer: Token limit
    Reasoning --> Timeout: Time limit

    ForcedAnswer --> [*]
    Timeout --> [*]
```

## Key Takeaways

1. **Simple but Effective**: String parsing for tool detection works reliably
2. **Defensive Programming**: Multiple termination conditions prevent runaway execution
3. **Retry Logic**: Exponential backoff handles transient failures
4. **Room for Optimization**: Token counting and tool execution have opportunities for improvement

## Potential Improvements

1. **Cache the tokenizer** instead of loading per call
2. **Use the sanity check** to validate model output
3. **Add structured logging** for better observability
4. **Parallelize tool execution** when multiple tools are called

## Next Steps

Now that we understand how the agent works, let's zoom out and examine the design patterns used throughout DeepResearch in our next post.

---

*Continue to [Blog 3: Patterns and Practices in DeepResearch](03-patterns-practices.md)*

"""Multi-turn ReAct Agent for DeepResearch.

This module implements the core agent for multi-turn information seeking using
the ReAct (Reasoning + Acting) paradigm. The agent coordinates LLM calls and
tool execution to answer complex questions through iterative research.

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
"""

import json
import json5
import os
from typing import Dict, Iterator, List, Literal, Optional, Tuple, Union
from qwen_agent.llm.schema import Message
from qwen_agent.utils.utils import build_text_completion_prompt
from openai import OpenAI, APIError, APIConnectionError, APITimeoutError
from transformers import AutoTokenizer
from datetime import datetime
from qwen_agent.agents.fncall_agent import FnCallAgent
from qwen_agent.llm import BaseChatModel
from qwen_agent.llm.schema import ASSISTANT, DEFAULT_SYSTEM_MESSAGE, Message
from qwen_agent.settings import MAX_LLM_CALL_PER_RUN
from qwen_agent.tools import BaseTool
from qwen_agent.utils.utils import format_as_text_message, merge_generate_cfgs
from prompt import *
import time
import asyncio

from tool_file import *
from tool_scholar import *
from tool_python import *
from tool_search import *
from tool_visit import *

OBS_START = '<tool_response>'
OBS_END = '\n</tool_response>'

MAX_LLM_CALL_PER_RUN = int(os.getenv('MAX_LLM_CALL_PER_RUN', 100))

TOOL_CLASS = [
    FileParser(),
    Scholar(),
    Visit(),
    Search(),
    PythonInterpreter(),
]
TOOL_MAP = {tool.name: tool for tool in TOOL_CLASS}

import random
import datetime


def today_date():
    """Get today's date in ISO format.

    Returns:
        str: Today's date formatted as 'YYYY-MM-DD'.
    """
    return datetime.date.today().strftime("%Y-%m-%d")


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
        llm_generate_cfg (dict): LLM generation parameters (temperature, top_p, etc.)
        llm_local_path (str): Path to model for tokenizer loading
        model (str): Model name for API calls

    Configuration:
        Required environment variables:
        - MODEL_PATH: Path to model weights
        - API keys for tools (SERPER_KEY_ID, JINA_API_KEYS, etc.)

        Optional environment variables:
        - MAX_LLM_CALL_PER_RUN: Max LLM calls per query (default: 100)
        - TIMEOUT_MINUTES: Query timeout in minutes (default: 150)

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

    def __init__(self,
                 function_list: Optional[List[Union[str, Dict, BaseTool]]] = None,
                 llm: Optional[Union[Dict, BaseChatModel]] = None,
                 **kwargs):
        """Initialize the MultiTurnReactAgent.

        Args:
            function_list: Optional list of tools to use. Not currently used.
            llm: Dictionary containing model configuration with keys:
                - 'model': Path to model weights for tokenizer
                - 'generate_cfg': Generation parameters (temperature, top_p, etc.)
            **kwargs: Additional arguments passed to parent class.
        """
        self.llm_generate_cfg = llm["generate_cfg"]
        self.llm_local_path = llm["model"]

    def sanity_check_output(self, content: str) -> bool:
        """Check if model output contains required thinking tags.

        Args:
            content: The model's response text.

        Returns:
            True if content contains both <think> and </think> tags.
        """
        return "<think>" in content and "</think>" in content
    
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
            Returns error string if unable to connect after all retries.

        Example:
            >>> agent = MultiTurnReactAgent(llm=config)
            >>> response = agent.call_server(
            ...     [{"role": "user", "content": "What is 2+2?"}],
            ...     planning_port=6001
            ... )
            >>> print(response)
            '<think>Simple math</think><answer>4</answer>'
        """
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
                print(f"--- Attempting to call the service, try {attempt + 1}/{max_tries} ---")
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
                content = chat_response.choices[0].message.content

                # OpenRouter provides API calling. If you want to use OpenRouter, you need to uncomment line 89 - 90.
                # reasoning_content = "<think>\n" + chat_response.choices[0].message.reasoning.strip() + "\n</think>"
                # content = reasoning_content + content                
                
                if content and content.strip():
                    print("--- Service call successful, received a valid response ---")
                    return content.strip()
                else:
                    print(f"Warning: Attempt {attempt + 1} received an empty response.")

            except (APIError, APIConnectionError, APITimeoutError) as e:
                print(f"Error: Attempt {attempt + 1} failed with an API or network error: {e}")
            except Exception as e:
                print(f"Error: Attempt {attempt + 1} failed with an unexpected error: {e}")

            if attempt < max_tries - 1:
                sleep_time = base_sleep_time * (2 ** attempt) + random.uniform(0, 1)
                sleep_time = min(sleep_time, 30) 
                
                print(f"Retrying in {sleep_time:.2f} seconds...")
                time.sleep(sleep_time)
            else:
                print("Error: All retry attempts have been exhausted. The call has failed.")
        
        return f"vllm server error!!!"

    def count_tokens(self, messages: List[Dict]) -> int:
        """Count tokens in a conversation using the model's tokenizer.

        Args:
            messages: List of message dictionaries with 'role' and 'content'.

        Returns:
            Total number of tokens in the formatted conversation.

        Example:
            >>> messages = [
            ...     {"role": "system", "content": "You are helpful."},
            ...     {"role": "user", "content": "Hello!"}
            ... ]
            >>> token_count = agent.count_tokens(messages)
            >>> print(f"Tokens: {token_count}")
        """
        tokenizer = AutoTokenizer.from_pretrained(self.llm_local_path)
        full_prompt = tokenizer.apply_chat_template(messages, tokenize=False)
        tokens = tokenizer(full_prompt, return_tensors="pt")
        token_count = len(tokens["input_ids"][0])

        return token_count

    def _run(self, data: dict, model: str, **kwargs) -> dict:
        """Process a single query through the ReAct loop.

        Main execution method that implements the ReAct paradigm. The agent
        iteratively reasons about the question, calls tools to gather information,
        and synthesizes an answer.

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

        Note:
            - Maximum context is 110K tokens
            - Timeout is 150 minutes
            - Maximum LLM calls determined by MAX_LLM_CALL_PER_RUN

        Example:
            >>> result = agent._run(
            ...     {
            ...         'item': {'question': 'What is ML?', 'answer': ''},
            ...         'planning_port': 6001
            ...     },
            ...     model='deepresearch-30b'
            ... )
            >>> print(result['termination'])
            'answer'
        """
        self.model = model
        try:
            question = data['item']['question']
        except:
            raw_msg = data['item']['messages'][1]["content"]
            question = raw_msg.split("User:")[1].strip() if "User:" in raw_msg else raw_msg

        start_time = time.time()
        planning_port = data['planning_port']
        answer = data['item']['answer']
        self.user_prompt = question
        system_prompt = SYSTEM_PROMPT
        cur_date = today_date()
        system_prompt = system_prompt + str(cur_date)
        messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": question}]
        num_llm_calls_available = MAX_LLM_CALL_PER_RUN
        round = 0
        while num_llm_calls_available > 0:
            # Check whether time is reached
            if time.time() - start_time > 150 * 60:  # 150 minutes in seconds
                prediction = 'No answer found after 2h30mins'
                termination = 'No answer found after 2h30mins'
                result = {
                    "question": question,
                    "answer": answer,
                    "messages": messages,
                    "prediction": prediction,
                    "termination": termination
                }
                return result
            round += 1
            num_llm_calls_available -= 1
            content = self.call_server(messages, planning_port)
            print(f'Round {round}: {content}')
            if '<tool_response>' in content:
                pos = content.find('<tool_response>')
                content = content[:pos]
            messages.append({"role": "assistant", "content": content.strip()})
            if '<tool_call>' in content and '</tool_call>' in content:
                tool_call = content.split('<tool_call>')[1].split('</tool_call>')[0]
                try:
                    if "python" in tool_call.lower():
                        try:
                            code_raw=content.split('<tool_call>')[1].split('</tool_call>')[0].split('<code>')[1].split('</code>')[0].strip()
                            result = TOOL_MAP['PythonInterpreter'].call(code_raw)
                        except:
                            result = "[Python Interpreter Error]: Formatting error."

                    else:
                        tool_call = json5.loads(tool_call)
                        tool_name = tool_call.get('name', '')
                        tool_args = tool_call.get('arguments', {})
                        result = self.custom_call_tool(tool_name, tool_args)

                except:
                    result = 'Error: Tool call is not a valid JSON. Tool call must contain a valid "name" and "arguments" field.'
                result = "<tool_response>\n" + result + "\n</tool_response>"
                # print(result)
                messages.append({"role": "user", "content": result})
            if '<answer>' in content and '</answer>' in content:
                termination = 'answer'
                break
            if num_llm_calls_available <= 0 and '<answer>' not in content:
                messages[-1]['content'] = 'Sorry, the number of llm calls exceeds the limit.'

            max_tokens = 110 * 1024
            token_count = self.count_tokens(messages)
            print(f"round: {round}, token count: {token_count}")

            if token_count > max_tokens:
                print(f"Token quantity exceeds the limit: {token_count} > {max_tokens}")
                
                messages[-1]['content'] = "You have now reached the maximum context length you can handle. You should stop making tool calls and, based on all the information above, think again and provide what you consider the most likely answer in the following format:<think>your final thinking</think>\n<answer>your answer</answer>"
                content = self.call_server(messages, planning_port)
                messages.append({"role": "assistant", "content": content.strip()})
                if '<answer>' in content and '</answer>' in content:
                    prediction = messages[-1]['content'].split('<answer>')[1].split('</answer>')[0]
                    termination = 'generate an answer as token limit reached'
                else:
                    prediction = messages[-1]['content']
                    termination = 'format error: generate an answer as token limit reached'
                result = {
                    "question": question,
                    "answer": answer,
                    "messages": messages,
                    "prediction": prediction,
                    "termination": termination
                }
                return result

        if '<answer>' in messages[-1]['content']:
            prediction = messages[-1]['content'].split('<answer>')[1].split('</answer>')[0]
            termination = 'answer'
        else:
            prediction = 'No answer found.'
            termination = 'answer not found'
            if num_llm_calls_available == 0:
                termination = 'exceed available llm calls'
        result = {
            "question": question,
            "answer": answer,
            "messages": messages,
            "prediction": prediction,
            "termination": termination
        }
        return result

    def custom_call_tool(self, tool_name: str, tool_args: dict, **kwargs) -> str:
        """Execute a tool call with the given arguments.

        Routes tool calls to the appropriate tool implementation and handles
        special cases like file parsing and Python interpretation.

        Args:
            tool_name: Name of the tool to call (e.g., 'search', 'visit', 'parse_file').
            tool_args: Dictionary of arguments to pass to the tool.
            **kwargs: Additional keyword arguments passed to the tool.

        Returns:
            String result from the tool execution, or error message if tool not found.

        Example:
            >>> result = agent.custom_call_tool(
            ...     'search',
            ...     {'query': ['Python tutorials']}
            ... )
            >>> print(result)
            'A Google search for "Python tutorials" found 10 results...'

        Note:
            File parser tool expects files in './eval_data/file_corpus' directory.
        """
        if tool_name in TOOL_MAP:
            tool_args["params"] = tool_args
            if "python" in tool_name.lower():
                result = TOOL_MAP['PythonInterpreter'].call(tool_args)
            elif tool_name == "parse_file":
                params = {"files": tool_args["files"]}
                
                raw_result = asyncio.run(TOOL_MAP[tool_name].call(params, file_root_path="./eval_data/file_corpus"))
                result = raw_result

                if not isinstance(raw_result, str):
                    result = str(raw_result)
            else:
                raw_result = TOOL_MAP[tool_name].call(tool_args, **kwargs)
                result = raw_result
            return result

        else:
            return f"Error: Tool {tool_name} not found"

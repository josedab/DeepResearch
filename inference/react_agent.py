import json
import json5
import os
import uuid
import sys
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

# Add parent directory to path for observability imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from observability import (
    ContextLogger,
    MetricsContext,
    ToolMetricsContext,
    span,
    add_span_attribute,
    add_span_event,
)
from observability.metrics import (
    TOOL_CALLS,
    TOOL_DURATION,
    LLM_CALLS_TOTAL,
    LLM_CALL_DURATION,
    LLM_CALL_RETRIES,
    TOKEN_USAGE_PER_ROUND,
    record_llm_call,
)

# Initialize logger
logger = ContextLogger('deepresearch.agent')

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
    return datetime.date.today().strftime("%Y-%m-%d")

class MultiTurnReactAgent(FnCallAgent):
    def __init__(self,
                 function_list: Optional[List[Union[str, Dict, BaseTool]]] = None,
                 llm: Optional[Union[Dict, BaseChatModel]] = None,
                 **kwargs):

        self.llm_generate_cfg = llm["generate_cfg"]
        self.llm_local_path = llm["model"]

    def sanity_check_output(self, content):
        return "<think>" in content and "</think>" in content
    
    def call_server(self, msgs, planning_port, max_tries=10):

        openai_api_key = "EMPTY"
        openai_api_base = f"http://127.0.0.1:{planning_port}/v1"

        client = OpenAI(
            api_key=openai_api_key,
            base_url=openai_api_base,
            timeout=600.0,
        )

        base_sleep_time = 1
        llm_call_start = time.time()

        for attempt in range(max_tries):
            try:
                logger.debug("Attempting LLM service call",
                    attempt=attempt + 1,
                    max_tries=max_tries,
                    port=planning_port
                )

                attempt_start = time.time()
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
                    duration = time.time() - llm_call_start
                    record_llm_call(duration, retries=attempt, success=True)
                    logger.debug("LLM service call successful",
                        duration_ms=int(duration * 1000),
                        retries=attempt,
                        response_length=len(content)
                    )
                    return content.strip()
                else:
                    logger.warning("LLM service returned empty response",
                        attempt=attempt + 1,
                        max_tries=max_tries
                    )

            except (APIError, APIConnectionError, APITimeoutError) as e:
                logger.error("LLM API/network error",
                    attempt=attempt + 1,
                    max_tries=max_tries,
                    error_type=type(e).__name__,
                    error=str(e)
                )
            except Exception as e:
                logger.error("Unexpected LLM call error",
                    attempt=attempt + 1,
                    max_tries=max_tries,
                    error_type=type(e).__name__,
                    error=str(e)
                )

            if attempt < max_tries - 1:
                sleep_time = base_sleep_time * (2 ** attempt) + random.uniform(0, 1)
                sleep_time = min(sleep_time, 30)

                logger.debug("Retrying LLM call",
                    sleep_time_s=round(sleep_time, 2),
                    next_attempt=attempt + 2
                )
                time.sleep(sleep_time)
            else:
                duration = time.time() - llm_call_start
                record_llm_call(duration, retries=attempt, success=False)
                logger.error("All LLM retry attempts exhausted",
                    total_attempts=max_tries,
                    total_duration_s=round(duration, 2)
                )

        return f"vllm server error!!!"

    def count_tokens(self, messages):
        tokenizer = AutoTokenizer.from_pretrained(self.llm_local_path) 
        full_prompt = tokenizer.apply_chat_template(messages, tokenize=False)
        tokens = tokenizer(full_prompt, return_tensors="pt")
        token_count = len(tokens["input_ids"][0])
        
        return token_count

    def _run(self, data: str, model: str, **kwargs) -> List[List[Message]]:
        self.model = model
        query_id = str(uuid.uuid4())

        try:
            question = data['item']['question']
        except:
            raw_msg = data['item']['messages'][1]["content"]
            question = raw_msg.split("User:")[1].strip() if "User:" in raw_msg else raw_msg

        # Set logging context for this query
        logger.set_context(query_id=query_id, model=model)
        logger.info("Query started",
            question_preview=question[:100] if len(question) > 100 else question,
            question_length=len(question)
        )

        start_time = time.time()
        planning_port = data['planning_port']
        answer = data['item']['answer']
        self.user_prompt = question
        system_prompt = SYSTEM_PROMPT
        cur_date = today_date()
        system_prompt = system_prompt + str(cur_date)
        messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": question}]
        num_llm_calls_available = MAX_LLM_CALL_PER_RUN
        round_num = 0
        token_count = 0

        with MetricsContext() as metrics_ctx:
            try:
                with span('agent.run', query_id=query_id, model=model):
                    while num_llm_calls_available > 0:
                        # Check whether time is reached
                        elapsed_time = time.time() - start_time
                        if elapsed_time > 150 * 60:  # 150 minutes in seconds
                            logger.warning("Query timeout reached",
                                elapsed_minutes=round(elapsed_time / 60, 2),
                                rounds=round_num
                            )
                            metrics_ctx.set_rounds(round_num)
                            metrics_ctx.set_tokens(token_count)
                            metrics_ctx.set_termination('timeout')

                            prediction = 'No answer found after 2h30mins'
                            termination = 'No answer found after 2h30mins'
                            result = {
                                "question": question,
                                "answer": answer,
                                "messages": messages,
                                "prediction": prediction,
                                "termination": termination
                            }
                            logger.clear_context()
                            return result

                        round_num += 1
                        num_llm_calls_available -= 1

                        with span('agent.round', round=round_num):
                            content = self.call_server(messages, planning_port)

                            logger.debug("Round completed",
                                round=round_num,
                                response_length=len(content),
                                has_tool_call='<tool_call>' in content,
                                has_answer='<answer>' in content
                            )

                            if '<tool_response>' in content:
                                pos = content.find('<tool_response>')
                                content = content[:pos]
                            messages.append({"role": "assistant", "content": content.strip()})

                            if '<tool_call>' in content and '</tool_call>' in content:
                                tool_call_raw = content.split('<tool_call>')[1].split('</tool_call>')[0]
                                try:
                                    if "python" in tool_call_raw.lower():
                                        tool_name = 'PythonInterpreter'
                                        tool_start = time.time()
                                        try:
                                            code_raw = content.split('<tool_call>')[1].split('</tool_call>')[0].split('<code>')[1].split('</code>')[0].strip()
                                            tool_result = TOOL_MAP['PythonInterpreter'].call(code_raw)
                                            tool_success = True
                                        except:
                                            tool_result = "[Python Interpreter Error]: Formatting error."
                                            tool_success = False
                                        tool_duration = time.time() - tool_start

                                        TOOL_CALLS.labels(tool_name=tool_name, status='success' if tool_success else 'error').inc()
                                        TOOL_DURATION.labels(tool_name=tool_name).observe(tool_duration)

                                        logger.info("Tool executed",
                                            tool=tool_name,
                                            duration_ms=int(tool_duration * 1000),
                                            success=tool_success
                                        )
                                    else:
                                        tool_call_parsed = json5.loads(tool_call_raw)
                                        tool_name = tool_call_parsed.get('name', 'unknown')
                                        tool_args = tool_call_parsed.get('arguments', {})

                                        tool_start = time.time()
                                        tool_result = self.custom_call_tool(tool_name, tool_args)
                                        tool_duration = time.time() - tool_start

                                        TOOL_CALLS.labels(tool_name=tool_name, status='success').inc()
                                        TOOL_DURATION.labels(tool_name=tool_name).observe(tool_duration)

                                        logger.info("Tool executed",
                                            tool=tool_name,
                                            duration_ms=int(tool_duration * 1000),
                                            args_summary=str(tool_args)[:100]
                                        )

                                except Exception as e:
                                    tool_result = 'Error: Tool call is not a valid JSON. Tool call must contain a valid "name" and "arguments" field.'
                                    logger.error("Tool call parsing failed",
                                        error=str(e),
                                        tool_call_raw=tool_call_raw[:200]
                                    )

                                tool_result = "<tool_response>\n" + tool_result + "\n</tool_response>"
                                messages.append({"role": "user", "content": tool_result})

                            if '<answer>' in content and '</answer>' in content:
                                termination = 'answer'
                                break

                            if num_llm_calls_available <= 0 and '<answer>' not in content:
                                messages[-1]['content'] = 'Sorry, the number of llm calls exceeds the limit.'

                            max_tokens = 110 * 1024
                            token_count = self.count_tokens(messages)

                            logger.debug("Token count update",
                                round=round_num,
                                token_count=token_count,
                                max_tokens=max_tokens
                            )

                            TOKEN_USAGE_PER_ROUND.observe(token_count)

                            if token_count > max_tokens:
                                logger.warning("Token limit exceeded",
                                    token_count=token_count,
                                    max_tokens=max_tokens,
                                    round=round_num
                                )

                                messages[-1]['content'] = "You have now reached the maximum context length you can handle. You should stop making tool calls and, based on all the information above, think again and provide what you consider the most likely answer in the following format:<think>your final thinking</think>\n<answer>your answer</answer>"
                                content = self.call_server(messages, planning_port)
                                messages.append({"role": "assistant", "content": content.strip()})

                                if '<answer>' in content and '</answer>' in content:
                                    prediction = messages[-1]['content'].split('<answer>')[1].split('</answer>')[0]
                                    termination = 'generate an answer as token limit reached'
                                else:
                                    prediction = messages[-1]['content']
                                    termination = 'format error: generate an answer as token limit reached'

                                metrics_ctx.set_rounds(round_num)
                                metrics_ctx.set_tokens(token_count)
                                metrics_ctx.set_termination('token_limit')

                                duration = time.time() - start_time
                                logger.info("Query completed",
                                    rounds=round_num,
                                    duration_s=round(duration, 2),
                                    tokens=token_count,
                                    termination=termination
                                )

                                result = {
                                    "question": question,
                                    "answer": answer,
                                    "messages": messages,
                                    "prediction": prediction,
                                    "termination": termination
                                }
                                logger.clear_context()
                                return result

                    # Determine final result
                    if '<answer>' in messages[-1]['content']:
                        prediction = messages[-1]['content'].split('<answer>')[1].split('</answer>')[0]
                        termination = 'answer'
                    else:
                        prediction = 'No answer found.'
                        termination = 'answer not found'
                        if num_llm_calls_available == 0:
                            termination = 'exceed available llm calls'

                    # Set metrics
                    metrics_ctx.set_rounds(round_num)
                    metrics_ctx.set_tokens(token_count)
                    metrics_ctx.set_termination(termination)

                    duration = time.time() - start_time
                    logger.info("Query completed",
                        rounds=round_num,
                        duration_s=round(duration, 2),
                        tokens=token_count,
                        termination=termination
                    )

                    result = {
                        "question": question,
                        "answer": answer,
                        "messages": messages,
                        "prediction": prediction,
                        "termination": termination
                    }

            except Exception as e:
                metrics_ctx.set_termination('error')
                logger.exception("Query failed with error", error=str(e))
                raise

            finally:
                logger.clear_context()

        return result

    def custom_call_tool(self, tool_name: str, tool_args: dict, **kwargs):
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

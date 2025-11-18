"""Python Interpreter Tool for DeepResearch.

This module provides a sandboxed Python code execution tool using SandboxFusion.
It allows agents to run Python code safely and retrieve execution results.

Example:
    >>> from tool_python import PythonInterpreter
    >>> interpreter = PythonInterpreter()
    >>> result = interpreter.call("print('Hello, World!')")
    >>> print(result)
    'stdout:\\nHello, World!'
"""

import re
from typing import Dict, List, Optional, Union
import json5
from qwen_agent.tools.base import BaseToolWithFileAccess, register_tool
from qwen_agent.utils.utils import extract_code
from sandbox_fusion import run_code, RunCodeRequest, RunStatus
from requests.exceptions import Timeout
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# Array of sandbox fusion endpoints
SANDBOX_FUSION_ENDPOINTS = []

# Fallback to single endpoint if environment variable exists
if 'SANDBOX_FUSION_ENDPOINT' in os.environ:
    SANDBOX_FUSION_ENDPOINTS = os.environ['SANDBOX_FUSION_ENDPOINT'].split(',')


@register_tool('PythonInterpreter', allow_overwrite=True)
class PythonInterpreter(BaseToolWithFileAccess):
    """Execute Python code in a sandboxed environment.

    This tool runs Python code safely using SandboxFusion endpoints with
    automatic retry logic and load balancing across multiple endpoints.

    Attributes:
        name (str): Tool identifier for agent use.
        description (str): Human-readable description for the LLM.
        parameters (dict): JSON schema defining expected input format.

    Configuration:
        Requires SANDBOX_FUSION_ENDPOINT environment variable with comma-separated
        list of sandbox endpoints.

    Example:
        >>> interpreter = PythonInterpreter()
        >>> result = interpreter.call("print(2 + 2)")
        >>> print(result)
        'stdout:\\n4'

    Note:
        - Code must use print() for visible output
        - Default timeout is 50 seconds
        - Retries up to 8 times across different endpoints
    """

    name = "PythonInterpreter"
    description = 'Execute Python code in a sandboxed environment. Use this to run Python code and get the execution results.\n**Make sure to use print() for any output you want to see in the results.**\nFor code parameters, use placeholders first, and then put the code within <code></code> XML tags, such as:\n<tool_call>\n{"purpose": <detailed-purpose-of-this-tool-call>, "name": <tool-name>, "arguments": {"code": ""}}\n<code>\nHere is the code.\n</code>\n</tool_call>\n'

    parameters = {
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "description": "The Python code to execute. Must be provided within <code></code> XML tags. Remember to use print() statements for any output you want to see.",
            }
        },
        "required": ["code"],
    }

    def __init__(self, cfg: Optional[Dict] = None):
        """Initialize the PythonInterpreter tool.

        Args:
            cfg: Optional configuration dictionary.
        """
        super().__init__(cfg)
    
    @property
    def args_format(self) -> str:
        """Get the argument format specification for this tool.

        Returns:
            String describing expected argument format.
        """
        fmt = self.cfg.get('args_format')
        if fmt is None:
            if has_chinese_chars([self.name_for_human, self.name, self.description, self.parameters]):
                fmt = 'The input for this tool should be a Markdown code block.'
            else:
                fmt = 'Enclose the code within triple backticks (`) at the beginning and end of the code.'
        return fmt

    def observation(self, tool: dict, tool_dict: dict, tool_results, empty_mode: bool = False, readpage: bool = False, max_observation_length: int = None, tokenizer=None) -> str:
        """Format tool results for observation.

        Args:
            tool: Tool metadata dictionary.
            tool_dict: Dictionary of available tools.
            tool_results: Results from tool execution.
            empty_mode: Whether to return empty for no results.
            readpage: Whether this is a readpage operation.
            max_observation_length: Maximum output length.
            tokenizer: Tokenizer for length calculation.

        Returns:
            Formatted tool results as string.
        """
        print('test')
        assert isinstance(tool_results, str), f"result of python code should be str, instead of {type(tool_results)}. {tool_results}"
        return tool_results

    @property
    def function(self) -> dict:
        """Get the function schema for this tool.

        Returns:
            Dictionary with name, description, and parameters.
        """
        return {
            'name': self.name,
            'description': self.description,
            'parameters': self.parameters,
        }

    def call(self, params, files=None, timeout: int = 50, **kwargs) -> str:
        """Execute Python code in the sandbox.

        Args:
            params: Python code string to execute.
            files: Optional list of files (not currently used).
            timeout: Execution timeout in seconds.
            **kwargs: Additional keyword arguments.

        Returns:
            String with stdout and stderr from execution, or error message.

        Example:
            >>> interpreter = PythonInterpreter()
            >>> result = interpreter.call("import math; print(math.pi)")
            >>> print(result)
            'stdout:\\n3.141592653589793'
        """
        try:
            code=params
            last_error = None
            for attempt in range(8):
                try:
                    # Randomly sample an endpoint for each attempt
                    endpoint = random.choice(SANDBOX_FUSION_ENDPOINTS)
                    print(f"Attempt {attempt + 1}/5 using endpoint: {endpoint}")
                    
                    code_result = run_code(RunCodeRequest(code=code, language='python', run_timeout=timeout), max_attempts=1, client_timeout=timeout, endpoint=endpoint)
                    print("[Python] Code Result", code_result)
                    result = []
                    if code_result.run_result.stdout:
                        result.append(f"stdout:\n{code_result.run_result.stdout}")
                    if code_result.run_result.stderr:
                        result.append(f"stderr:\n{code_result.run_result.stderr}")
                    if code_result.run_result.execution_time >= timeout-1:
                        result.append(f"[PythonInterpreter Error] TimeoutError: Execution timed out.")
                    result = '\n'.join(result)
                    print('SUCCESS RUNNING TOOL')
                    return result if result.strip() else 'Finished execution.'

                except Timeout as e:
                    last_error = f'[Python Interpreter Error] TimeoutError: Execution timed out on endpoint {endpoint}.'
                    print(f"Timeout on attempt {attempt + 1}: {last_error}")
                    if attempt == 4:  # Last attempt
                        return last_error
                    continue
                
                except Exception as e:
                    last_error = f'[Python Interpreter Error]: {str(e)} on endpoint {endpoint}'
                    print(f"Error on attempt {attempt + 1}: {last_error}")
                    if attempt == 4:  # Last attempt
                        return last_error
                    continue

            return last_error if last_error else '[Python Interpreter Error]: All attempts failed.'

        except Exception as e:
            return f"[Python Interpreter Error]: {str(e)}"

    def call_specific_endpoint(self, params: Union[str, dict], endpoint: str, timeout: Optional[int] = 30, **kwargs) -> tuple:
        """Test a specific sandbox endpoint directly.

        Used for testing and debugging specific endpoints.

        Args:
            params: Python code to execute (string or dict with 'code' key).
            endpoint: Specific sandbox endpoint URL to test.
            timeout: Execution timeout in seconds.
            **kwargs: Additional keyword arguments.

        Returns:
            Tuple of (success: bool, result: str, execution_time: float or None).
        """
        try:
            if type(params) is str:
                params = json5.loads(params)
            code = params.get('code', '')
            if not code:
                code = params.get('raw', '')
            triple_match = re.search(r'```[^\n]*\n(.+?)```', code, re.DOTALL)
            if triple_match:
                code = triple_match.group(1)
        except Exception:
            code = extract_code(params)

        if not code.strip():
            return False, '[Python Interpreter Error]: Empty code.'

        try:
            start_time = time.time()
            code_result = run_code(RunCodeRequest(code=code, language='python', run_timeout=timeout), 
                                 max_attempts=1, client_timeout=timeout, endpoint=endpoint)
            end_time = time.time()
            
            result = []
            if code_result.run_result.stdout:
                result.append(f"stdout:\n{code_result.run_result.stdout}")
            if code_result.run_result.stderr:
                result.append(f"stderr:\n{code_result.run_result.stderr}")
            
            result = '\n'.join(result)
            execution_time = end_time - start_time
            return True, result if result.strip() else 'Finished execution.', execution_time

        except Timeout as e:
            return False, f'[Python Interpreter Error] TimeoutError: Execution timed out.', None
        except Exception as e:
            return False, f'[Python Interpreter Error]: {str(e)}', None

"""
Parallel tool executor module for executing multiple tools concurrently.

This module provides a ThreadPoolExecutor-based approach to execute
multiple tool calls in parallel, reducing total query time.
"""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class ToolExecutor:
    """Execute multiple tools in parallel."""

    def __init__(self, tool_map: Dict, max_workers: int = 10):
        """Initialize the tool executor.

        Args:
            tool_map: Dictionary mapping tool names to tool instances
            max_workers: Maximum number of concurrent workers
        """
        self.tool_map = tool_map
        self.max_workers = max_workers

    def execute(self, tool_calls: List[Dict], **kwargs) -> List[Dict[str, Any]]:
        """Execute multiple tool calls in parallel.

        Args:
            tool_calls: List of tool call dicts with 'name' and 'arguments'
            **kwargs: Additional keyword arguments passed to tools

        Returns:
            List of results in same order as input
        """
        if not tool_calls:
            return []

        if len(tool_calls) == 1:
            # Single call, no parallelism needed
            return [self._execute_single(tool_calls[0], **kwargs)]

        # Separate thread-safe from non-thread-safe tools
        safe_calls = []
        unsafe_calls = []

        for idx, call in enumerate(tool_calls):
            tool_name = call.get('name', '')
            if tool_name in self.tool_map:
                tool = self.tool_map[tool_name]
                # Check if tool has thread_safe attribute, default to True
                is_thread_safe = getattr(tool, 'thread_safe', True)
                if is_thread_safe:
                    safe_calls.append((idx, call))
                else:
                    unsafe_calls.append((idx, call))
            else:
                # Unknown tool, treat as safe (will return error anyway)
                safe_calls.append((idx, call))

        results = [None] * len(tool_calls)

        # Execute thread-safe calls in parallel
        if safe_calls:
            with ThreadPoolExecutor(max_workers=min(self.max_workers, len(safe_calls))) as executor:
                future_to_idx = {
                    executor.submit(
                        self._execute_single, call, **kwargs
                    ): idx for idx, call in safe_calls
                }

                for future in as_completed(future_to_idx):
                    idx = future_to_idx[future]
                    try:
                        results[idx] = future.result()
                    except Exception as e:
                        results[idx] = {
                            'success': False,
                            'error': str(e),
                            'tool_name': tool_calls[idx].get('name', 'unknown')
                        }

        # Execute non-thread-safe calls sequentially
        for idx, call in unsafe_calls:
            results[idx] = self._execute_single(call, **kwargs)

        return results

    def _execute_single(self, tool_call: Dict, **kwargs) -> Dict[str, Any]:
        """Execute a single tool call.

        Args:
            tool_call: Tool call dict with 'name' and 'arguments'
            **kwargs: Additional keyword arguments passed to tools

        Returns:
            Dict with 'success', 'result'/'error', and 'tool_name'
        """
        tool_name = tool_call.get('name', '')
        tool_args = tool_call.get('arguments', {})

        if tool_name not in self.tool_map:
            return {
                'success': False,
                'error': f"Tool '{tool_name}' not found",
                'tool_name': tool_name
            }

        try:
            # Handle different tool types
            if tool_name == 'PythonInterpreter':
                # Python tool expects code directly
                code = tool_args.get('code', '')
                result = self.tool_map[tool_name].call(code)
            elif tool_name == 'parse_file':
                # FileParser is async and needs special handling
                params = {"files": tool_args.get("files", [])}
                file_root_path = kwargs.get('file_root_path', "./eval_data/file_corpus")
                raw_result = asyncio.run(
                    self.tool_map[tool_name].call(params, file_root_path=file_root_path)
                )
                result = raw_result if isinstance(raw_result, str) else str(raw_result)
            else:
                # Standard tool call
                tool_args["params"] = tool_args
                result = self.tool_map[tool_name].call(tool_args, **kwargs)

            return {
                'success': True,
                'result': result,
                'tool_name': tool_name
            }
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return {
                'success': False,
                'error': str(e),
                'tool_name': tool_name
            }


def execute_tools_parallel(
    tool_calls: List[Dict],
    tool_map: Dict,
    max_workers: int = 10,
    **kwargs
) -> List[Dict[str, Any]]:
    """Convenience function to execute tools in parallel.

    Args:
        tool_calls: List of tool call dicts
        tool_map: Dictionary mapping tool names to tool instances
        max_workers: Maximum number of concurrent workers
        **kwargs: Additional keyword arguments passed to tools

    Returns:
        List of results in same order as input
    """
    executor = ToolExecutor(tool_map, max_workers)
    return executor.execute(tool_calls, **kwargs)


class AsyncToolExecutor:
    """Async-compatible tool executor for mixed sync/async tools.

    This executor can handle both synchronous and asynchronous tools,
    running them concurrently using asyncio.
    """

    def __init__(self, tool_map: Dict, max_concurrent: int = 10):
        """Initialize the async tool executor.

        Args:
            tool_map: Dictionary mapping tool names to tool instances
            max_concurrent: Maximum number of concurrent executions
        """
        self.tool_map = tool_map
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def execute(self, tool_calls: List[Dict], **kwargs) -> List[Dict[str, Any]]:
        """Execute multiple tool calls concurrently.

        Args:
            tool_calls: List of tool call dicts
            **kwargs: Additional keyword arguments passed to tools

        Returns:
            List of results in same order as input
        """
        if not tool_calls:
            return []

        tasks = []
        for idx, call in enumerate(tool_calls):
            task = self._execute_with_semaphore(call, idx, **kwargs)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results and handle exceptions
        processed_results = []
        for idx, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    'success': False,
                    'error': str(result),
                    'tool_name': tool_calls[idx].get('name', 'unknown')
                })
            else:
                processed_results.append(result)

        return processed_results

    async def _execute_with_semaphore(
        self, tool_call: Dict, idx: int, **kwargs
    ) -> Dict[str, Any]:
        """Execute a tool call with semaphore for concurrency control.

        Args:
            tool_call: Tool call dict
            idx: Index of the tool call
            **kwargs: Additional keyword arguments

        Returns:
            Result dict
        """
        async with self.semaphore:
            return await self._execute_single_async(tool_call, **kwargs)

    async def _execute_single_async(self, tool_call: Dict, **kwargs) -> Dict[str, Any]:
        """Execute a single tool call asynchronously.

        Args:
            tool_call: Tool call dict
            **kwargs: Additional keyword arguments

        Returns:
            Result dict
        """
        tool_name = tool_call.get('name', '')
        tool_args = tool_call.get('arguments', {})

        if tool_name not in self.tool_map:
            return {
                'success': False,
                'error': f"Tool '{tool_name}' not found",
                'tool_name': tool_name
            }

        try:
            tool = self.tool_map[tool_name]

            # Check if the tool's call method is async
            if tool_name == 'parse_file':
                # FileParser is async
                params = {"files": tool_args.get("files", [])}
                file_root_path = kwargs.get('file_root_path', "./eval_data/file_corpus")
                result = await tool.call(params, file_root_path=file_root_path)
                if not isinstance(result, str):
                    result = str(result)
            elif tool_name == 'PythonInterpreter':
                # Python tool - run in executor to not block
                code = tool_args.get('code', '')
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None, lambda: tool.call(code)
                )
            else:
                # Standard sync tools - run in executor
                tool_args["params"] = tool_args
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None, lambda: tool.call(tool_args, **kwargs)
                )

            return {
                'success': True,
                'result': result,
                'tool_name': tool_name
            }
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return {
                'success': False,
                'error': str(e),
                'tool_name': tool_name
            }

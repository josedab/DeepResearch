"""
Tokenizer caching to avoid reloading tokenizers repeatedly.

This module provides a singleton-like cache for HuggingFace tokenizers
to reduce memory usage and initialization time.
"""

from transformers import AutoTokenizer
from typing import Dict, Optional


class TokenizerCache:
    """Cache for HuggingFace tokenizer instances."""

    _instances: Dict[str, AutoTokenizer] = {}

    @classmethod
    def get(cls, model_path: str, **kwargs) -> AutoTokenizer:
        """Get or create a tokenizer instance.

        Args:
            model_path: The model path or name to load the tokenizer from.
            **kwargs: Additional arguments to pass to AutoTokenizer.from_pretrained.

        Returns:
            The tokenizer instance.
        """
        if model_path not in cls._instances:
            print(f"[TokenizerCache] Loading tokenizer for: {model_path}")
            cls._instances[model_path] = AutoTokenizer.from_pretrained(
                model_path,
                **kwargs
            )
        return cls._instances[model_path]

    @classmethod
    def clear(cls, model_path: Optional[str] = None):
        """Clear cached tokenizer(s).

        Args:
            model_path: Specific model to clear, or None to clear all.
        """
        if model_path:
            cls._instances.pop(model_path, None)
        else:
            cls._instances.clear()

    @classmethod
    def size(cls) -> int:
        """Return the number of cached tokenizers."""
        return len(cls._instances)

    @classmethod
    def list_cached(cls):
        """List all cached tokenizer model paths."""
        return list(cls._instances.keys())

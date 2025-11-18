# RFC-0002: Configuration Management

**Status:** Draft
**Author:** Analysis Team
**Created:** 2025-11-18
**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Summary

Centralize all configuration into a typed configuration system with validation, documentation, and environment-specific overrides.

## Motivation

Configuration in DeepResearch is currently scattered:

```python
# react_agent.py
MAX_LLM_CALL_PER_RUN = int(os.getenv('MAX_LLM_CALL_PER_RUN', 100))

# tool_visit.py
VISIT_SERVER_TIMEOUT = int(os.getenv("VISIT_SERVER_TIMEOUT", 200))
WEBCONTENT_MAXLENGTH = int(os.getenv("WEBCONTENT_MAXLENGTH", 150000))

# Multiple files
SERPER_KEY = os.environ.get('SERPER_KEY_ID')
```

**Problems:**
1. No validation at startup (fail fast)
2. No documentation of available options
3. No type safety
4. Hard to see all configuration in one place
5. Magic numbers scattered in code

## Detailed Design

### Configuration Schema

```python
# config.py
from dataclasses import dataclass, field
from typing import List, Optional
import os

@dataclass
class LLMConfig:
    """Configuration for LLM inference."""
    model_path: str
    temperature: float = 0.85
    top_p: float = 0.95
    presence_penalty: float = 1.1
    max_tokens_per_response: int = 10000

@dataclass
class AgentConfig:
    """Configuration for agent behavior."""
    max_llm_calls_per_run: int = 100
    max_context_tokens: int = 112640  # 110 * 1024
    timeout_minutes: int = 150

@dataclass
class ToolConfig:
    """Configuration for tools."""
    # Search
    serper_api_key: str = ""

    # Visit
    jina_api_keys: str = ""
    visit_timeout: int = 200
    webcontent_max_length: int = 150000
    summary_model_name: str = ""

    # Python
    sandbox_fusion_endpoints: List[str] = field(default_factory=list)

    # File parser
    use_idp: bool = True
    idp_timeout: int = 150000

@dataclass
class APIConfig:
    """Configuration for external APIs."""
    api_key: str = ""
    api_base: str = ""
    dashscope_api_key: str = ""

@dataclass
class InferenceConfig:
    """Configuration for inference execution."""
    planning_ports: List[int] = field(default_factory=lambda: [6001, 6002, 6003, 6004, 6005, 6006, 6007, 6008])
    max_workers: int = 30
    rollout_count: int = 3

@dataclass
class DeepResearchConfig:
    """Root configuration for DeepResearch."""
    llm: LLMConfig
    agent: AgentConfig
    tools: ToolConfig
    api: APIConfig
    inference: InferenceConfig

    @classmethod
    def from_env(cls) -> 'DeepResearchConfig':
        """Load configuration from environment variables."""
        return cls(
            llm=LLMConfig(
                model_path=os.environ.get('MODEL_PATH', ''),
                temperature=float(os.environ.get('TEMPERATURE', 0.85)),
                top_p=float(os.environ.get('TOP_P', 0.95)),
                presence_penalty=float(os.environ.get('PRESENCE_PENALTY', 1.1)),
            ),
            agent=AgentConfig(
                max_llm_calls_per_run=int(os.environ.get('MAX_LLM_CALL_PER_RUN', 100)),
                max_context_tokens=int(os.environ.get('MAX_CONTEXT_TOKENS', 112640)),
                timeout_minutes=int(os.environ.get('TIMEOUT_MINUTES', 150)),
            ),
            tools=ToolConfig(
                serper_api_key=os.environ.get('SERPER_KEY_ID', ''),
                jina_api_keys=os.environ.get('JINA_API_KEYS', ''),
                visit_timeout=int(os.environ.get('VISIT_SERVER_TIMEOUT', 200)),
                webcontent_max_length=int(os.environ.get('WEBCONTENT_MAXLENGTH', 150000)),
                summary_model_name=os.environ.get('SUMMARY_MODEL_NAME', ''),
                sandbox_fusion_endpoints=os.environ.get('SANDBOX_FUSION_ENDPOINT', '').split(','),
                use_idp=os.environ.get('USE_IDP', 'true').lower() == 'true',
            ),
            api=APIConfig(
                api_key=os.environ.get('API_KEY', ''),
                api_base=os.environ.get('API_BASE', ''),
                dashscope_api_key=os.environ.get('DASHSCOPE_API_KEY', ''),
            ),
            inference=InferenceConfig(
                max_workers=int(os.environ.get('MAX_WORKERS', 30)),
                rollout_count=int(os.environ.get('ROLLOUT_COUNT', 3)),
            ),
        )

    def validate(self) -> List[str]:
        """Validate configuration and return list of errors."""
        errors = []

        # Required fields
        if not self.llm.model_path:
            errors.append("MODEL_PATH is required")

        if not self.tools.serper_api_key:
            errors.append("SERPER_KEY_ID is required for search")

        if not self.tools.jina_api_keys:
            errors.append("JINA_API_KEYS is required for visit")

        # Value ranges
        if not 0 <= self.llm.temperature <= 2:
            errors.append(f"TEMPERATURE must be 0-2, got {self.llm.temperature}")

        if self.agent.max_llm_calls_per_run < 1:
            errors.append("MAX_LLM_CALL_PER_RUN must be >= 1")

        return errors

# Global config instance
_config: Optional[DeepResearchConfig] = None

def get_config() -> DeepResearchConfig:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = DeepResearchConfig.from_env()
        errors = _config.validate()
        if errors:
            raise ValueError(f"Configuration errors: {errors}")
    return _config

def reset_config():
    """Reset config for testing."""
    global _config
    _config = None
```

### Usage in Code

#### Before

```python
# react_agent.py
MAX_LLM_CALL_PER_RUN = int(os.getenv('MAX_LLM_CALL_PER_RUN', 100))

class MultiTurnReactAgent:
    def _run(self, data, model, **kwargs):
        if time.time() - start_time > 150 * 60:  # Magic number
            ...
        max_tokens = 110 * 1024  # Magic number
```

#### After

```python
# react_agent.py
from config import get_config

class MultiTurnReactAgent:
    def __init__(self, ...):
        self.config = get_config()

    def _run(self, data, model, **kwargs):
        timeout_seconds = self.config.agent.timeout_minutes * 60
        if time.time() - start_time > timeout_seconds:
            ...
        max_tokens = self.config.agent.max_context_tokens
```

### Configuration File Support

```python
# config.py (additional method)
import yaml

@classmethod
def from_file(cls, path: str) -> 'DeepResearchConfig':
    """Load configuration from YAML file."""
    with open(path) as f:
        data = yaml.safe_load(f)

    return cls(
        llm=LLMConfig(**data.get('llm', {})),
        agent=AgentConfig(**data.get('agent', {})),
        tools=ToolConfig(**data.get('tools', {})),
        api=APIConfig(**data.get('api', {})),
        inference=InferenceConfig(**data.get('inference', {})),
    )
```

### Example Config File

```yaml
# config.yaml
llm:
  model_path: /models/deepresearch-30b
  temperature: 0.85
  presence_penalty: 1.1

agent:
  max_llm_calls_per_run: 100
  max_context_tokens: 112640
  timeout_minutes: 150

tools:
  visit_timeout: 200
  webcontent_max_length: 150000
  use_idp: true

inference:
  max_workers: 30
  rollout_count: 3
```

### Documentation Generation

```python
# config.py
def generate_docs() -> str:
    """Generate markdown documentation for configuration."""
    docs = ["# Configuration Reference\n"]

    for config_class in [LLMConfig, AgentConfig, ToolConfig, APIConfig, InferenceConfig]:
        docs.append(f"## {config_class.__name__}\n")
        docs.append(f"{config_class.__doc__}\n")

        for field_name, field_info in config_class.__dataclass_fields__.items():
            env_var = field_name.upper()
            default = field_info.default if field_info.default is not field_info.default_factory else "[]"
            docs.append(f"- **{env_var}**: {field_info.type} (default: `{default}`)")

        docs.append("\n")

    return "\n".join(docs)
```

## Example Usage

### Application Startup

```python
# main.py
from config import get_config

def main():
    try:
        config = get_config()
        print(f"Loaded configuration for model: {config.llm.model_path}")
    except ValueError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)

    # Use config
    agent = MultiTurnReactAgent(config=config)
```

### Testing

```python
# test_config.py
from config import DeepResearchConfig, reset_config
from unittest.mock import patch

def test_config_validation():
    reset_config()
    with patch.dict(os.environ, {'MODEL_PATH': ''}):
        config = DeepResearchConfig.from_env()
        errors = config.validate()
        assert 'MODEL_PATH is required' in errors
```

## Implementation Plan

### Day 1
- [ ] Create config.py with dataclasses
- [ ] Implement from_env() method
- [ ] Implement validate() method

### Day 2
- [ ] Update react_agent.py to use config
- [ ] Update all tool files to use config
- [ ] Update run_multi_react.py

### Day 3
- [ ] Add YAML file support
- [ ] Generate documentation
- [ ] Add tests

## Backwards Compatibility

Environment variables continue to work. This is additive—existing deployments won't break.

## Alternatives Considered

1. **Pydantic**: More features but heavier dependency
2. **ConfigParser**: Less type safety
3. **JSON Schema**: Good validation but more complex

Dataclasses provide a good balance of simplicity and type safety.

## Open Questions

1. Should we support multiple config file formats (YAML, TOML, JSON)?
2. Should secrets be handled differently?
3. Do we need hot-reload capability?

## Success Criteria

- [ ] All configuration in one file
- [ ] Startup validation catches missing required values
- [ ] Configuration is documented
- [ ] No magic numbers in code

## Effort Estimation

**Total: 3 dev-days**
- Config module: 1 day
- Code updates: 1 day
- Documentation & tests: 1 day

---

*This RFC enables better observability (RFC-0003) by centralizing configuration.*

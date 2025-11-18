# DeepResearch Configuration Reference

This document describes all configuration options for DeepResearch. Configuration can be set via environment variables or a YAML configuration file.

## Quick Start

1. **Environment Variables**: Set environment variables before running DeepResearch
2. **YAML File**: Create a `config.yaml` file from `config.example.yaml` and load it using `load_config_from_file()`

## Configuration Loading Order

1. Default values from dataclass definitions
2. Environment variables (override defaults)
3. YAML file (when explicitly loaded)

## LLM Configuration

Configuration for LLM inference.

| Field | Environment Variable | Type | Default | Description |
|-------|---------------------|------|---------|-------------|
| `model_path` | `MODEL_PATH` | str | `""` | Path to the LLM model |
| `temperature` | `TEMPERATURE` | float | `0.85` | Sampling temperature (0-2) |
| `top_p` | `TOP_P` | float | `0.95` | Top-p sampling parameter (0-1) |
| `presence_penalty` | `PRESENCE_PENALTY` | float | `1.1` | Presence penalty for generation |
| `max_tokens_per_response` | `MAX_TOKENS_PER_RESPONSE` | int | `10000` | Maximum tokens per LLM response |
| `max_input_tokens` | `MAX_INPUT_TOKENS` | int | `320000` | Maximum input tokens for LLM |

## Agent Configuration

Configuration for agent behavior.

| Field | Environment Variable | Type | Default | Description |
|-------|---------------------|------|---------|-------------|
| `max_llm_calls_per_run` | `MAX_LLM_CALL_PER_RUN` | int | `100` | Maximum LLM API calls per execution |
| `max_context_tokens` | `MAX_CONTEXT_TOKENS` | int | `112640` | Maximum context tokens (110 * 1024) |
| `timeout_minutes` | `TIMEOUT_MINUTES` | int | `150` | Execution timeout in minutes |
| `base_sleep_time` | `BASE_SLEEP_TIME` | float | `1.0` | Base retry backoff time in seconds |
| `max_sleep_time` | `MAX_SLEEP_TIME` | float | `30.0` | Maximum retry backoff time in seconds |
| `max_retries` | `MAX_RETRIES` | int | `10` | Maximum number of retry attempts |

## Visit Tool Configuration

Configuration for the web page visiting tool.

| Field | Environment Variable | Type | Default | Description |
|-------|---------------------|------|---------|-------------|
| `timeout` | `VISIT_SERVER_TIMEOUT` | int | `200` | Web page fetch timeout in seconds |
| `webcontent_max_length` | `WEBCONTENT_MAXLENGTH` | int | `150000` | Maximum characters for web content |
| `max_tokens` | `VISIT_MAX_TOKENS` | int | `95000` | Default token truncation limit |
| `fallback_truncate_length` | `VISIT_FALLBACK_TRUNCATE` | int | `25000` | Final fallback truncation length |
| `truncate_ratio` | `VISIT_TRUNCATE_RATIO` | float | `0.7` | Content truncation ratio on retry |
| `max_retries` | `VISIT_SERVER_MAX_RETRIES` | int | `1` | Maximum retries for summary generation |
| `summary_retries` | `VISIT_SUMMARY_RETRIES` | int | `3` | Maximum summary retry attempts |
| `multiple_url_timeout` | `VISIT_MULTIPLE_URL_TIMEOUT` | int | `900` | Timeout for multiple URLs (15 minutes) |
| `parse_retry_times` | `VISIT_PARSE_RETRY_TIMES` | int | `2` | JSON parse retry counter |

**Additional Environment Variables:**
- `JINA_API_KEYS`: API key for Jina page reading service
- `API_KEY`: API key for summary LLM service
- `API_BASE`: API base URL for summary service
- `SUMMARY_MODEL_NAME`: Model name for content summarization

## Search Tool Configuration

Configuration for web search tools.

| Field | Environment Variable | Type | Default | Description |
|-------|---------------------|------|---------|-------------|
| `serper_api_key` | `SERPER_KEY_ID` | str | `""` | Serper API key for Google/Scholar search |
| `retry_attempts` | `SEARCH_RETRY_ATTEMPTS` | int | `5` | Maximum retry attempts for API calls |
| `scholar_max_workers` | `SCHOLAR_MAX_WORKERS` | int | `3` | Thread pool workers for Scholar search |

## Python Tool Configuration

Configuration for Python code execution tool.

| Field | Environment Variable | Type | Default | Description |
|-------|---------------------|------|---------|-------------|
| `sandbox_fusion_endpoints` | `SANDBOX_FUSION_ENDPOINT` | List[str] | `[]` | Comma-separated sandbox endpoints |
| `timeout` | `PYTHON_SANDBOX_TIMEOUT` | int | `50` | Default execution timeout in seconds |
| `max_attempts` | `PYTHON_MAX_ATTEMPTS` | int | `8` | Maximum execution attempts |
| `final_check_attempts` | `PYTHON_FINAL_CHECK_ATTEMPTS` | int | `4` | Attempts before final error return |

## File Tool Configuration

Configuration for file parsing tools.

| Field | Environment Variable | Type | Default | Description |
|-------|---------------------|------|---------|-------------|
| `use_idp` | `USE_IDP` | bool | `true` | Enable Alibaba IDP for document parsing |
| `idp_timeout` | `IDP_TIMEOUT` | int | `150000` | IDP processing timeout in milliseconds |
| `idp_key_id` | `IDP_KEY_ID` | str | `""` | Alibaba IDP access key ID |
| `idp_key_secret` | `IDP_KEY_SECRET` | str | `""` | Alibaba IDP access key secret |
| `idp_batch_size` | `IDP_BATCH_SIZE` | int | `3000` | IDP batch size for layout processing |
| `idp_max_retries` | `IDP_MAX_RETRIES` | int | `10` | Maximum IDP status check attempts |
| `idp_sleep_interval` | `IDP_SLEEP_INTERVAL` | int | `10` | Wait time between IDP checks in seconds |
| `max_response_length` | `FILE_MAX_RESPONSE_LENGTH` | int | `30000` | Maximum response length for file parsing |
| `chunk_size` | `FILE_CHUNK_SIZE` | int | `1048576` | File reading chunk size (1MB) |
| `sample_rows` | `FILE_SAMPLE_ROWS` | int | `3` | Sample rows for schema extraction |
| `csv_dtype_rows` | `CSV_DTYPE_ROWS` | int | `100` | Rows to read for CSV dtype inference |

## Video Tool Configuration

Configuration for video/audio analysis tool.

| Field | Environment Variable | Type | Default | Description |
|-------|---------------------|------|---------|-------------|
| `dashscope_api_key` | `DASHSCOPE_API_KEY` | str | `""` | DashScope API key |
| `dashscope_api_base` | `DASHSCOPE_API_BASE` | str | `""` | DashScope API base URL |
| `video_model_name` | `VIDEO_MODEL_NAME` | str | `"qwen-omni-turbo"` | Model for video processing |
| `video_analysis_model_name` | `VIDEO_ANALYSIS_MODEL_NAME` | str | `"qwen-plus-latest"` | Model for video analysis |
| `max_file_size` | `VIDEO_MAX_FILE_SIZE` | int | `524288000` | Maximum file size (500MB) |
| `default_frames` | `VIDEO_DEFAULT_FRAMES` | int | `8` | Default video frames to extract |
| `max_frames` | `VIDEO_MAX_FRAMES` | int | `50` | Maximum frames cap |
| `timeout_cap` | `VIDEO_TIMEOUT_CAP` | int | `300` | Timeout cap in seconds |
| `retry_attempts` | `VIDEO_RETRY_ATTEMPTS` | int | `3` | HTTP request retry attempts |
| `retry_delay` | `VIDEO_RETRY_DELAY` | int | `1` | Retry delay in seconds |
| `chunk_size` | `VIDEO_CHUNK_SIZE` | int | `8192` | HTTP response chunk size |
| `project_root` | `PROJECT_ROOT` | str | `""` | Project root path (defaults to cwd) |

## API Configuration

Configuration for external APIs.

| Field | Environment Variable | Type | Default | Description |
|-------|---------------------|------|---------|-------------|
| `api_key` | `API_KEY` | str | `""` | General API key |
| `api_base` | `API_BASE` | str | `""` | General API base URL |
| `dashscope_api_key` | `DASHSCOPE_API_KEY` | str | `""` | DashScope API key |

## Inference Configuration

Configuration for inference execution.

| Field | Environment Variable | Type | Default | Description |
|-------|---------------------|------|---------|-------------|
| `planning_ports` | `PLANNING_PORTS` | List[int] | `[6001-6008]` | Comma-separated port list |
| `max_workers` | `MAX_WORKERS` | int | `30` | Maximum concurrent workers |
| `rollout_count` | `ROLLOUT_COUNT` | int | `3` | Number of rollouts |

## Usage Examples

### Loading from Environment Variables

```python
from config import get_config

# Configuration loads automatically from environment
config = get_config()

# Access configuration values
print(f"Model path: {config.llm.model_path}")
print(f"Max LLM calls: {config.agent.max_llm_calls_per_run}")
print(f"Serper API key: {config.tools.search.serper_api_key}")
```

### Loading from YAML File

```python
from config import load_config_from_file

# Load configuration from file
config = load_config_from_file('config.yaml')

# Use the loaded configuration
print(f"Temperature: {config.llm.temperature}")
```

### Validation

```python
from config import DeepResearchConfig

config = DeepResearchConfig.from_env()

# Validate all settings
errors = config.validate()
if errors:
    print(f"Configuration errors: {errors}")

# Validate specific functionality
search_errors = config.validate_required_for_search()
if search_errors:
    print(f"Search configuration missing: {search_errors}")
```

### Testing Configuration

```python
from config import reset_config, set_config, DeepResearchConfig

# Reset config for testing
reset_config()

# Set custom config for testing
test_config = DeepResearchConfig()
test_config.llm.temperature = 0.5
set_config(test_config)
```

## Backwards Compatibility

All existing environment variables continue to work. This configuration system is additive and won't break existing deployments.

## Validation Rules

The configuration system validates:

- Temperature must be between 0 and 2
- Top_p must be between 0 and 1
- max_llm_calls_per_run must be >= 1
- timeout_minutes must be >= 1
- Various timeout and limit values must be positive

Additional validation methods check for required API keys when specific features are used:
- `validate_required_for_search()` - Checks for Serper API key
- `validate_required_for_visit()` - Checks for Jina API key
- `validate_required_for_python()` - Checks for sandbox endpoints
- `validate_required_for_idp()` - Checks for IDP credentials
- `validate_required_for_video()` - Checks for DashScope API key

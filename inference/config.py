"""
Configuration Management for DeepResearch

This module provides a centralized, typed configuration system with validation,
documentation generation, and environment-specific overrides.

Based on RFC-0002: Configuration Management
"""

from dataclasses import dataclass, field
from typing import List, Optional
import os
import yaml


@dataclass
class LLMConfig:
    """Configuration for LLM inference."""
    model_path: str = ""
    temperature: float = 0.85
    top_p: float = 0.95
    presence_penalty: float = 1.1
    max_tokens_per_response: int = 10000
    max_input_tokens: int = 320000


@dataclass
class AgentConfig:
    """Configuration for agent behavior."""
    max_llm_calls_per_run: int = 100
    max_context_tokens: int = 112640  # 110 * 1024
    timeout_minutes: int = 150
    base_sleep_time: float = 1.0
    max_sleep_time: float = 30.0
    max_retries: int = 10


@dataclass
class VisitToolConfig:
    """Configuration for the visit tool."""
    timeout: int = 200
    webcontent_max_length: int = 150000
    max_tokens: int = 95000
    fallback_truncate_length: int = 25000
    truncate_ratio: float = 0.7
    max_retries: int = 1
    summary_retries: int = 3
    multiple_url_timeout: int = 900  # 15 minutes
    parse_retry_times: int = 2


@dataclass
class SearchToolConfig:
    """Configuration for search tools."""
    serper_api_key: str = ""
    retry_attempts: int = 5
    scholar_max_workers: int = 3


@dataclass
class PythonToolConfig:
    """Configuration for Python code execution tool."""
    sandbox_fusion_endpoints: List[str] = field(default_factory=list)
    timeout: int = 50
    max_attempts: int = 8
    final_check_attempts: int = 4


@dataclass
class FileToolConfig:
    """Configuration for file parsing tools."""
    use_idp: bool = True
    idp_timeout: int = 150000
    idp_key_id: str = ""
    idp_key_secret: str = ""
    idp_batch_size: int = 3000
    idp_max_retries: int = 10
    idp_sleep_interval: int = 10
    max_response_length: int = 30000
    chunk_size: int = 1048576  # 1MB
    sample_rows: int = 3
    csv_dtype_rows: int = 100


@dataclass
class VideoToolConfig:
    """Configuration for video/audio analysis tool."""
    dashscope_api_key: str = ""
    dashscope_api_base: str = ""
    video_model_name: str = "qwen-omni-turbo"
    video_analysis_model_name: str = "qwen-plus-latest"
    max_file_size: int = 524288000  # 500MB
    default_frames: int = 8
    max_frames: int = 50
    timeout_cap: int = 300
    retry_attempts: int = 3
    retry_delay: int = 1
    chunk_size: int = 8192
    project_root: str = ""


@dataclass
class ToolConfig:
    """Configuration for all tools."""
    # API keys
    jina_api_keys: str = ""
    summary_model_name: str = ""

    # Tool-specific configs
    visit: VisitToolConfig = field(default_factory=VisitToolConfig)
    search: SearchToolConfig = field(default_factory=SearchToolConfig)
    python: PythonToolConfig = field(default_factory=PythonToolConfig)
    file: FileToolConfig = field(default_factory=FileToolConfig)
    video: VideoToolConfig = field(default_factory=VideoToolConfig)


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
    llm: LLMConfig = field(default_factory=LLMConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    tools: ToolConfig = field(default_factory=ToolConfig)
    api: APIConfig = field(default_factory=APIConfig)
    inference: InferenceConfig = field(default_factory=InferenceConfig)

    @classmethod
    def from_env(cls) -> 'DeepResearchConfig':
        """Load configuration from environment variables."""
        # Parse sandbox endpoints
        sandbox_endpoints_str = os.environ.get('SANDBOX_FUSION_ENDPOINT', '')
        sandbox_endpoints = [ep.strip() for ep in sandbox_endpoints_str.split(',') if ep.strip()]

        # Parse planning ports if provided
        planning_ports_str = os.environ.get('PLANNING_PORTS', '')
        if planning_ports_str:
            planning_ports = [int(p.strip()) for p in planning_ports_str.split(',') if p.strip()]
        else:
            planning_ports = [6001, 6002, 6003, 6004, 6005, 6006, 6007, 6008]

        return cls(
            llm=LLMConfig(
                model_path=os.environ.get('MODEL_PATH', ''),
                temperature=float(os.environ.get('TEMPERATURE', 0.85)),
                top_p=float(os.environ.get('TOP_P', 0.95)),
                presence_penalty=float(os.environ.get('PRESENCE_PENALTY', 1.1)),
                max_tokens_per_response=int(os.environ.get('MAX_TOKENS_PER_RESPONSE', 10000)),
                max_input_tokens=int(os.environ.get('MAX_INPUT_TOKENS', 320000)),
            ),
            agent=AgentConfig(
                max_llm_calls_per_run=int(os.environ.get('MAX_LLM_CALL_PER_RUN', 100)),
                max_context_tokens=int(os.environ.get('MAX_CONTEXT_TOKENS', 112640)),
                timeout_minutes=int(os.environ.get('TIMEOUT_MINUTES', 150)),
                base_sleep_time=float(os.environ.get('BASE_SLEEP_TIME', 1.0)),
                max_sleep_time=float(os.environ.get('MAX_SLEEP_TIME', 30.0)),
                max_retries=int(os.environ.get('MAX_RETRIES', 10)),
            ),
            tools=ToolConfig(
                jina_api_keys=os.environ.get('JINA_API_KEYS', ''),
                summary_model_name=os.environ.get('SUMMARY_MODEL_NAME', ''),
                visit=VisitToolConfig(
                    timeout=int(os.environ.get('VISIT_SERVER_TIMEOUT', 200)),
                    webcontent_max_length=int(os.environ.get('WEBCONTENT_MAXLENGTH', 150000)),
                    max_tokens=int(os.environ.get('VISIT_MAX_TOKENS', 95000)),
                    fallback_truncate_length=int(os.environ.get('VISIT_FALLBACK_TRUNCATE', 25000)),
                    truncate_ratio=float(os.environ.get('VISIT_TRUNCATE_RATIO', 0.7)),
                    max_retries=int(os.environ.get('VISIT_SERVER_MAX_RETRIES', 1)),
                    summary_retries=int(os.environ.get('VISIT_SUMMARY_RETRIES', 3)),
                    multiple_url_timeout=int(os.environ.get('VISIT_MULTIPLE_URL_TIMEOUT', 900)),
                    parse_retry_times=int(os.environ.get('VISIT_PARSE_RETRY_TIMES', 2)),
                ),
                search=SearchToolConfig(
                    serper_api_key=os.environ.get('SERPER_KEY_ID', ''),
                    retry_attempts=int(os.environ.get('SEARCH_RETRY_ATTEMPTS', 5)),
                    scholar_max_workers=int(os.environ.get('SCHOLAR_MAX_WORKERS', 3)),
                ),
                python=PythonToolConfig(
                    sandbox_fusion_endpoints=sandbox_endpoints,
                    timeout=int(os.environ.get('PYTHON_SANDBOX_TIMEOUT', 50)),
                    max_attempts=int(os.environ.get('PYTHON_MAX_ATTEMPTS', 8)),
                    final_check_attempts=int(os.environ.get('PYTHON_FINAL_CHECK_ATTEMPTS', 4)),
                ),
                file=FileToolConfig(
                    use_idp=os.environ.get('USE_IDP', 'true').lower() == 'true',
                    idp_timeout=int(os.environ.get('IDP_TIMEOUT', 150000)),
                    idp_key_id=os.environ.get('IDP_KEY_ID', ''),
                    idp_key_secret=os.environ.get('IDP_KEY_SECRET', ''),
                    idp_batch_size=int(os.environ.get('IDP_BATCH_SIZE', 3000)),
                    idp_max_retries=int(os.environ.get('IDP_MAX_RETRIES', 10)),
                    idp_sleep_interval=int(os.environ.get('IDP_SLEEP_INTERVAL', 10)),
                    max_response_length=int(os.environ.get('FILE_MAX_RESPONSE_LENGTH', 30000)),
                    chunk_size=int(os.environ.get('FILE_CHUNK_SIZE', 1048576)),
                    sample_rows=int(os.environ.get('FILE_SAMPLE_ROWS', 3)),
                    csv_dtype_rows=int(os.environ.get('CSV_DTYPE_ROWS', 100)),
                ),
                video=VideoToolConfig(
                    dashscope_api_key=os.environ.get('DASHSCOPE_API_KEY', ''),
                    dashscope_api_base=os.environ.get('DASHSCOPE_API_BASE', ''),
                    video_model_name=os.environ.get('VIDEO_MODEL_NAME', 'qwen-omni-turbo'),
                    video_analysis_model_name=os.environ.get('VIDEO_ANALYSIS_MODEL_NAME', 'qwen-plus-latest'),
                    max_file_size=int(os.environ.get('VIDEO_MAX_FILE_SIZE', 524288000)),
                    default_frames=int(os.environ.get('VIDEO_DEFAULT_FRAMES', 8)),
                    max_frames=int(os.environ.get('VIDEO_MAX_FRAMES', 50)),
                    timeout_cap=int(os.environ.get('VIDEO_TIMEOUT_CAP', 300)),
                    retry_attempts=int(os.environ.get('VIDEO_RETRY_ATTEMPTS', 3)),
                    retry_delay=int(os.environ.get('VIDEO_RETRY_DELAY', 1)),
                    chunk_size=int(os.environ.get('VIDEO_CHUNK_SIZE', 8192)),
                    project_root=os.environ.get('PROJECT_ROOT', os.getcwd()),
                ),
            ),
            api=APIConfig(
                api_key=os.environ.get('API_KEY', ''),
                api_base=os.environ.get('API_BASE', ''),
                dashscope_api_key=os.environ.get('DASHSCOPE_API_KEY', ''),
            ),
            inference=InferenceConfig(
                planning_ports=planning_ports,
                max_workers=int(os.environ.get('MAX_WORKERS', 30)),
                rollout_count=int(os.environ.get('ROLLOUT_COUNT', 3)),
            ),
        )

    @classmethod
    def from_file(cls, path: str) -> 'DeepResearchConfig':
        """Load configuration from YAML file."""
        with open(path) as f:
            data = yaml.safe_load(f)

        # Helper to create nested config objects
        def create_tool_config(data: dict) -> ToolConfig:
            tools_data = data.get('tools', {})
            return ToolConfig(
                jina_api_keys=tools_data.get('jina_api_keys', ''),
                summary_model_name=tools_data.get('summary_model_name', ''),
                visit=VisitToolConfig(**tools_data.get('visit', {})),
                search=SearchToolConfig(**tools_data.get('search', {})),
                python=PythonToolConfig(**tools_data.get('python', {})),
                file=FileToolConfig(**tools_data.get('file', {})),
                video=VideoToolConfig(**tools_data.get('video', {})),
            )

        return cls(
            llm=LLMConfig(**data.get('llm', {})),
            agent=AgentConfig(**data.get('agent', {})),
            tools=create_tool_config(data),
            api=APIConfig(**data.get('api', {})),
            inference=InferenceConfig(**data.get('inference', {})),
        )

    def validate(self) -> List[str]:
        """Validate configuration and return list of errors."""
        errors = []

        # Value ranges
        if not 0 <= self.llm.temperature <= 2:
            errors.append(f"TEMPERATURE must be 0-2, got {self.llm.temperature}")

        if not 0 <= self.llm.top_p <= 1:
            errors.append(f"TOP_P must be 0-1, got {self.llm.top_p}")

        if self.agent.max_llm_calls_per_run < 1:
            errors.append("MAX_LLM_CALL_PER_RUN must be >= 1")

        if self.agent.timeout_minutes < 1:
            errors.append("TIMEOUT_MINUTES must be >= 1")

        if self.tools.visit.timeout < 1:
            errors.append("VISIT_SERVER_TIMEOUT must be >= 1")

        if self.tools.visit.webcontent_max_length < 1:
            errors.append("WEBCONTENT_MAXLENGTH must be >= 1")

        if self.tools.file.idp_timeout < 1:
            errors.append("IDP_TIMEOUT must be >= 1")

        if self.tools.video.max_file_size < 1:
            errors.append("VIDEO_MAX_FILE_SIZE must be >= 1")

        if self.tools.video.default_frames < 1:
            errors.append("VIDEO_DEFAULT_FRAMES must be >= 1")

        return errors

    def validate_required_for_search(self) -> List[str]:
        """Validate required fields for search functionality."""
        errors = []
        if not self.tools.search.serper_api_key:
            errors.append("SERPER_KEY_ID is required for search")
        return errors

    def validate_required_for_visit(self) -> List[str]:
        """Validate required fields for visit functionality."""
        errors = []
        if not self.tools.jina_api_keys:
            errors.append("JINA_API_KEYS is required for visit")
        return errors

    def validate_required_for_idp(self) -> List[str]:
        """Validate required fields for IDP functionality."""
        errors = []
        if self.tools.file.use_idp:
            if not self.tools.file.idp_key_id:
                errors.append("IDP_KEY_ID is required when USE_IDP is true")
            if not self.tools.file.idp_key_secret:
                errors.append("IDP_KEY_SECRET is required when USE_IDP is true")
        return errors

    def validate_required_for_python(self) -> List[str]:
        """Validate required fields for Python sandbox functionality."""
        errors = []
        if not self.tools.python.sandbox_fusion_endpoints:
            errors.append("SANDBOX_FUSION_ENDPOINT is required for Python execution")
        return errors

    def validate_required_for_video(self) -> List[str]:
        """Validate required fields for video analysis functionality."""
        errors = []
        if not self.tools.video.dashscope_api_key:
            errors.append("DASHSCOPE_API_KEY is required for video analysis")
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


def load_config_from_file(path: str) -> DeepResearchConfig:
    """Load configuration from a YAML file and set it as the global config."""
    global _config
    _config = DeepResearchConfig.from_file(path)
    errors = _config.validate()
    if errors:
        raise ValueError(f"Configuration errors: {errors}")
    return _config


def reset_config():
    """Reset config for testing."""
    global _config
    _config = None


def set_config(config: DeepResearchConfig):
    """Set a custom configuration (useful for testing)."""
    global _config
    _config = config


def generate_docs() -> str:
    """Generate markdown documentation for configuration."""
    docs = ["# Configuration Reference\n"]
    docs.append("This document describes all configuration options for DeepResearch.\n")
    docs.append("Configuration can be set via environment variables or a YAML configuration file.\n")

    # Environment variable mapping
    env_mappings = {
        'LLMConfig': {
            'model_path': 'MODEL_PATH',
            'temperature': 'TEMPERATURE',
            'top_p': 'TOP_P',
            'presence_penalty': 'PRESENCE_PENALTY',
            'max_tokens_per_response': 'MAX_TOKENS_PER_RESPONSE',
            'max_input_tokens': 'MAX_INPUT_TOKENS',
        },
        'AgentConfig': {
            'max_llm_calls_per_run': 'MAX_LLM_CALL_PER_RUN',
            'max_context_tokens': 'MAX_CONTEXT_TOKENS',
            'timeout_minutes': 'TIMEOUT_MINUTES',
            'base_sleep_time': 'BASE_SLEEP_TIME',
            'max_sleep_time': 'MAX_SLEEP_TIME',
            'max_retries': 'MAX_RETRIES',
        },
        'VisitToolConfig': {
            'timeout': 'VISIT_SERVER_TIMEOUT',
            'webcontent_max_length': 'WEBCONTENT_MAXLENGTH',
            'max_tokens': 'VISIT_MAX_TOKENS',
            'max_retries': 'VISIT_SERVER_MAX_RETRIES',
        },
        'SearchToolConfig': {
            'serper_api_key': 'SERPER_KEY_ID',
            'retry_attempts': 'SEARCH_RETRY_ATTEMPTS',
            'scholar_max_workers': 'SCHOLAR_MAX_WORKERS',
        },
        'PythonToolConfig': {
            'sandbox_fusion_endpoints': 'SANDBOX_FUSION_ENDPOINT',
            'timeout': 'PYTHON_SANDBOX_TIMEOUT',
            'max_attempts': 'PYTHON_MAX_ATTEMPTS',
        },
        'FileToolConfig': {
            'use_idp': 'USE_IDP',
            'idp_timeout': 'IDP_TIMEOUT',
            'idp_key_id': 'IDP_KEY_ID',
            'idp_key_secret': 'IDP_KEY_SECRET',
        },
        'VideoToolConfig': {
            'dashscope_api_key': 'DASHSCOPE_API_KEY',
            'video_model_name': 'VIDEO_MODEL_NAME',
            'max_file_size': 'VIDEO_MAX_FILE_SIZE',
            'default_frames': 'VIDEO_DEFAULT_FRAMES',
        },
        'APIConfig': {
            'api_key': 'API_KEY',
            'api_base': 'API_BASE',
            'dashscope_api_key': 'DASHSCOPE_API_KEY',
        },
        'InferenceConfig': {
            'planning_ports': 'PLANNING_PORTS',
            'max_workers': 'MAX_WORKERS',
            'rollout_count': 'ROLLOUT_COUNT',
        },
    }

    config_classes = [
        (LLMConfig, "LLM Configuration"),
        (AgentConfig, "Agent Configuration"),
        (VisitToolConfig, "Visit Tool Configuration"),
        (SearchToolConfig, "Search Tool Configuration"),
        (PythonToolConfig, "Python Tool Configuration"),
        (FileToolConfig, "File Tool Configuration"),
        (VideoToolConfig, "Video Tool Configuration"),
        (APIConfig, "API Configuration"),
        (InferenceConfig, "Inference Configuration"),
    ]

    for config_class, title in config_classes:
        docs.append(f"## {title}\n")
        docs.append(f"{config_class.__doc__}\n")

        class_name = config_class.__name__
        mappings = env_mappings.get(class_name, {})

        for field_name, field_info in config_class.__dataclass_fields__.items():
            env_var = mappings.get(field_name, field_name.upper())

            # Get default value
            if field_info.default is not field_info.default_factory:
                default = field_info.default
            elif field_info.default_factory is not field_info.default_factory:
                try:
                    default = field_info.default_factory()
                except TypeError:
                    default = "[]"
            else:
                default = "N/A"

            # Format type
            field_type = str(field_info.type).replace('typing.', '')

            docs.append(f"- **{env_var}** (`{field_name}`): {field_type}")
            docs.append(f"  - Default: `{default}`")

        docs.append("\n")

    return "\n".join(docs)


if __name__ == "__main__":
    # Generate documentation when run directly
    print(generate_docs())

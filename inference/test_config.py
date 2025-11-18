"""
Tests for the DeepResearch configuration management system.

Based on RFC-0002: Configuration Management
"""

import os
import tempfile
import pytest
from unittest.mock import patch
import yaml

from config import (
    DeepResearchConfig,
    LLMConfig,
    AgentConfig,
    ToolConfig,
    VisitToolConfig,
    SearchToolConfig,
    PythonToolConfig,
    FileToolConfig,
    VideoToolConfig,
    APIConfig,
    InferenceConfig,
    get_config,
    reset_config,
    load_config_from_file,
    set_config,
    generate_docs,
)


class TestConfigDataclasses:
    """Test configuration dataclass structures."""

    def test_llm_config_defaults(self):
        """Test LLMConfig has correct default values."""
        config = LLMConfig()
        assert config.model_path == ""
        assert config.temperature == 0.85
        assert config.top_p == 0.95
        assert config.presence_penalty == 1.1
        assert config.max_tokens_per_response == 10000
        assert config.max_input_tokens == 320000

    def test_agent_config_defaults(self):
        """Test AgentConfig has correct default values."""
        config = AgentConfig()
        assert config.max_llm_calls_per_run == 100
        assert config.max_context_tokens == 112640
        assert config.timeout_minutes == 150
        assert config.base_sleep_time == 1.0
        assert config.max_sleep_time == 30.0
        assert config.max_retries == 10

    def test_visit_tool_config_defaults(self):
        """Test VisitToolConfig has correct default values."""
        config = VisitToolConfig()
        assert config.timeout == 200
        assert config.webcontent_max_length == 150000
        assert config.max_tokens == 95000
        assert config.fallback_truncate_length == 25000
        assert config.truncate_ratio == 0.7

    def test_search_tool_config_defaults(self):
        """Test SearchToolConfig has correct default values."""
        config = SearchToolConfig()
        assert config.serper_api_key == ""
        assert config.retry_attempts == 5
        assert config.scholar_max_workers == 3

    def test_python_tool_config_defaults(self):
        """Test PythonToolConfig has correct default values."""
        config = PythonToolConfig()
        assert config.sandbox_fusion_endpoints == []
        assert config.timeout == 50
        assert config.max_attempts == 8

    def test_inference_config_defaults(self):
        """Test InferenceConfig has correct default values."""
        config = InferenceConfig()
        assert config.planning_ports == [6001, 6002, 6003, 6004, 6005, 6006, 6007, 6008]
        assert config.max_workers == 30
        assert config.rollout_count == 3


class TestConfigFromEnv:
    """Test loading configuration from environment variables."""

    def setup_method(self):
        """Reset config before each test."""
        reset_config()

    def test_from_env_with_defaults(self):
        """Test loading config with default environment."""
        with patch.dict(os.environ, {}, clear=True):
            config = DeepResearchConfig.from_env()
            assert config.llm.model_path == ""
            assert config.llm.temperature == 0.85
            assert config.agent.max_llm_calls_per_run == 100

    def test_from_env_with_custom_values(self):
        """Test loading config with custom environment variables."""
        env_vars = {
            'MODEL_PATH': '/custom/model/path',
            'TEMPERATURE': '0.7',
            'MAX_LLM_CALL_PER_RUN': '50',
            'VISIT_SERVER_TIMEOUT': '300',
            'SERPER_KEY_ID': 'test-serper-key',
            'MAX_WORKERS': '40',
        }
        with patch.dict(os.environ, env_vars, clear=True):
            config = DeepResearchConfig.from_env()
            assert config.llm.model_path == '/custom/model/path'
            assert config.llm.temperature == 0.7
            assert config.agent.max_llm_calls_per_run == 50
            assert config.tools.visit.timeout == 300
            assert config.tools.search.serper_api_key == 'test-serper-key'
            assert config.inference.max_workers == 40

    def test_from_env_parses_sandbox_endpoints(self):
        """Test parsing comma-separated sandbox endpoints."""
        env_vars = {
            'SANDBOX_FUSION_ENDPOINT': 'http://localhost:8001,http://localhost:8002,http://localhost:8003',
        }
        with patch.dict(os.environ, env_vars, clear=True):
            config = DeepResearchConfig.from_env()
            assert len(config.tools.python.sandbox_fusion_endpoints) == 3
            assert 'http://localhost:8001' in config.tools.python.sandbox_fusion_endpoints

    def test_from_env_parses_planning_ports(self):
        """Test parsing planning ports from environment."""
        env_vars = {
            'PLANNING_PORTS': '7001,7002,7003',
        }
        with patch.dict(os.environ, env_vars, clear=True):
            config = DeepResearchConfig.from_env()
            assert config.inference.planning_ports == [7001, 7002, 7003]

    def test_from_env_use_idp_boolean(self):
        """Test parsing USE_IDP boolean value."""
        with patch.dict(os.environ, {'USE_IDP': 'false'}, clear=True):
            config = DeepResearchConfig.from_env()
            assert config.tools.file.use_idp is False

        with patch.dict(os.environ, {'USE_IDP': 'true'}, clear=True):
            config = DeepResearchConfig.from_env()
            assert config.tools.file.use_idp is True


class TestConfigValidation:
    """Test configuration validation."""

    def test_validate_temperature_range(self):
        """Test temperature range validation."""
        config = DeepResearchConfig()
        config.llm.temperature = 2.5
        errors = config.validate()
        assert any('TEMPERATURE' in err for err in errors)

    def test_validate_top_p_range(self):
        """Test top_p range validation."""
        config = DeepResearchConfig()
        config.llm.top_p = 1.5
        errors = config.validate()
        assert any('TOP_P' in err for err in errors)

    def test_validate_max_llm_calls(self):
        """Test max_llm_calls_per_run validation."""
        config = DeepResearchConfig()
        config.agent.max_llm_calls_per_run = 0
        errors = config.validate()
        assert any('MAX_LLM_CALL_PER_RUN' in err for err in errors)

    def test_validate_timeout_minutes(self):
        """Test timeout_minutes validation."""
        config = DeepResearchConfig()
        config.agent.timeout_minutes = 0
        errors = config.validate()
        assert any('TIMEOUT_MINUTES' in err for err in errors)

    def test_validate_valid_config(self):
        """Test that valid config returns no errors."""
        config = DeepResearchConfig()
        errors = config.validate()
        assert len(errors) == 0

    def test_validate_required_for_search(self):
        """Test validation for search functionality."""
        config = DeepResearchConfig()
        config.tools.search.serper_api_key = ""
        errors = config.validate_required_for_search()
        assert any('SERPER_KEY_ID' in err for err in errors)

        config.tools.search.serper_api_key = "test-key"
        errors = config.validate_required_for_search()
        assert len(errors) == 0

    def test_validate_required_for_visit(self):
        """Test validation for visit functionality."""
        config = DeepResearchConfig()
        config.tools.jina_api_keys = ""
        errors = config.validate_required_for_visit()
        assert any('JINA_API_KEYS' in err for err in errors)

    def test_validate_required_for_python(self):
        """Test validation for Python sandbox functionality."""
        config = DeepResearchConfig()
        config.tools.python.sandbox_fusion_endpoints = []
        errors = config.validate_required_for_python()
        assert any('SANDBOX_FUSION_ENDPOINT' in err for err in errors)


class TestConfigFromFile:
    """Test loading configuration from YAML files."""

    def test_from_file_basic(self):
        """Test loading config from a YAML file."""
        yaml_content = """
llm:
  model_path: /models/test-model
  temperature: 0.9

agent:
  max_llm_calls_per_run: 200
  timeout_minutes: 60

inference:
  max_workers: 50
  rollout_count: 5
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            config = DeepResearchConfig.from_file(temp_path)
            assert config.llm.model_path == '/models/test-model'
            assert config.llm.temperature == 0.9
            assert config.agent.max_llm_calls_per_run == 200
            assert config.agent.timeout_minutes == 60
            assert config.inference.max_workers == 50
            assert config.inference.rollout_count == 5
        finally:
            os.unlink(temp_path)

    def test_from_file_with_nested_tools(self):
        """Test loading tool configurations from YAML."""
        yaml_content = """
tools:
  jina_api_keys: "test-jina-key"
  visit:
    timeout: 500
    max_tokens: 50000
  search:
    serper_api_key: "test-serper-key"
    retry_attempts: 10
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            config = DeepResearchConfig.from_file(temp_path)
            assert config.tools.jina_api_keys == 'test-jina-key'
            assert config.tools.visit.timeout == 500
            assert config.tools.visit.max_tokens == 50000
            assert config.tools.search.serper_api_key == 'test-serper-key'
            assert config.tools.search.retry_attempts == 10
        finally:
            os.unlink(temp_path)


class TestGlobalConfig:
    """Test global configuration management."""

    def setup_method(self):
        """Reset config before each test."""
        reset_config()

    def test_get_config_singleton(self):
        """Test that get_config returns the same instance."""
        with patch.dict(os.environ, {}, clear=True):
            config1 = get_config()
            config2 = get_config()
            assert config1 is config2

    def test_reset_config(self):
        """Test resetting the global config."""
        with patch.dict(os.environ, {}, clear=True):
            config1 = get_config()
            reset_config()
            config2 = get_config()
            # After reset, should get a new instance
            assert config1 is not config2

    def test_set_config(self):
        """Test setting a custom config."""
        custom_config = DeepResearchConfig()
        custom_config.llm.model_path = '/custom/path'
        set_config(custom_config)

        config = get_config()
        assert config.llm.model_path == '/custom/path'

    def test_load_config_from_file(self):
        """Test loading config from file and setting as global."""
        yaml_content = """
llm:
  model_path: /file/model/path
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            config = load_config_from_file(temp_path)
            assert config.llm.model_path == '/file/model/path'

            # Should now be the global config
            global_config = get_config()
            assert global_config.llm.model_path == '/file/model/path'
        finally:
            os.unlink(temp_path)


class TestGenerateDocs:
    """Test documentation generation."""

    def test_generate_docs_content(self):
        """Test that generate_docs produces valid markdown."""
        docs = generate_docs()

        # Check for main sections
        assert '# Configuration Reference' in docs
        assert '## LLM Configuration' in docs
        assert '## Agent Configuration' in docs
        assert '## Visit Tool Configuration' in docs
        assert '## Search Tool Configuration' in docs

        # Check for environment variable references
        assert 'MODEL_PATH' in docs
        assert 'TEMPERATURE' in docs
        assert 'MAX_LLM_CALL_PER_RUN' in docs
        assert 'VISIT_SERVER_TIMEOUT' in docs
        assert 'SERPER_KEY_ID' in docs

    def test_generate_docs_format(self):
        """Test that docs are properly formatted."""
        docs = generate_docs()

        # Check markdown formatting
        assert docs.count('##') > 5  # Should have multiple sections
        assert '- **' in docs  # Should have bold field names
        assert 'Default:' in docs  # Should show defaults


class TestConfigIntegration:
    """Integration tests for the configuration system."""

    def setup_method(self):
        """Reset config before each test."""
        reset_config()

    def test_full_config_workflow(self):
        """Test complete workflow: env -> file -> override -> validate."""
        # Start with environment config
        env_vars = {
            'MODEL_PATH': '/env/model',
            'SERPER_KEY_ID': 'env-serper-key',
        }
        with patch.dict(os.environ, env_vars, clear=True):
            config = get_config()
            assert config.llm.model_path == '/env/model'

        reset_config()

        # Load from file
        yaml_content = """
llm:
  model_path: /file/model
  temperature: 0.5
tools:
  search:
    serper_api_key: file-serper-key
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            config = load_config_from_file(temp_path)
            assert config.llm.model_path == '/file/model'
            assert config.llm.temperature == 0.5
            assert config.tools.search.serper_api_key == 'file-serper-key'

            # Validate
            errors = config.validate()
            assert len(errors) == 0
        finally:
            os.unlink(temp_path)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

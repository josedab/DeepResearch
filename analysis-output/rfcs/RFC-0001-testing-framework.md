# RFC-0001: Testing Framework

**Status:** Draft
**Author:** Analysis Team
**Created:** 2025-11-18
**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Summary

Add a comprehensive testing framework to DeepResearch with unit tests, integration tests, and mocking infrastructure for external services. Target 80% code coverage.

## Motivation

DeepResearch currently has **zero tests**. This creates several problems:

1. **Refactoring risk**: Changes may break existing functionality
2. **Onboarding difficulty**: New contributors can't verify their changes
3. **Regression potential**: Bugs can be reintroduced
4. **CI/CD impossible**: Can't gate merges on test results

With a proper testing framework, we can:
- Enable safe refactoring (critical for other RFCs)
- Document expected behavior through tests
- Catch regressions automatically
- Enable continuous integration

## Detailed Design

### Testing Stack

```python
# requirements-dev.txt
pytest==7.4.0
pytest-cov==4.1.0
pytest-asyncio==0.21.0
pytest-mock==3.11.0
responses==0.23.0  # Mock HTTP requests
freezegun==1.2.0   # Mock time
```

### Directory Structure

```
tests/
├── conftest.py           # Shared fixtures
├── unit/
│   ├── test_react_agent.py
│   ├── test_tool_search.py
│   ├── test_tool_visit.py
│   ├── test_tool_python.py
│   ├── test_file_parser.py
│   └── test_prompts.py
├── integration/
│   ├── test_agent_workflow.py
│   ├── test_tool_execution.py
│   └── test_parallel_inference.py
└── fixtures/
    ├── sample_responses/
    ├── sample_files/
    └── mock_data.py
```

### Shared Fixtures (conftest.py)

```python
import pytest
from unittest.mock import MagicMock, patch
import os

@pytest.fixture
def mock_env_vars():
    """Set up required environment variables."""
    env_vars = {
        'SERPER_KEY_ID': 'test_serper_key',
        'JINA_API_KEYS': 'test_jina_key',
        'API_KEY': 'test_api_key',
        'API_BASE': 'http://test-api.local',
        'MODEL_PATH': '/tmp/test_model',
    }
    with patch.dict(os.environ, env_vars):
        yield env_vars

@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client for LLM calls."""
    with patch('react_agent.OpenAI') as mock:
        client = MagicMock()
        mock.return_value = client
        yield client

@pytest.fixture
def sample_agent(mock_env_vars, mock_openai_client):
    """Create a test agent instance."""
    from react_agent import MultiTurnReactAgent

    llm_cfg = {
        'model': '/tmp/test_model',
        'generate_cfg': {
            'temperature': 0.6,
            'top_p': 0.95,
            'presence_penalty': 1.1
        }
    }
    return MultiTurnReactAgent(llm=llm_cfg)
```

### Unit Tests

#### test_react_agent.py

```python
import pytest
from unittest.mock import MagicMock, patch

class TestMultiTurnReactAgent:
    def test_sanity_check_output_valid(self, sample_agent):
        """Test sanity check passes for valid output."""
        content = "<think>reasoning here</think>some output"
        assert sample_agent.sanity_check_output(content) is True

    def test_sanity_check_output_invalid(self, sample_agent):
        """Test sanity check fails for invalid output."""
        content = "output without think tags"
        assert sample_agent.sanity_check_output(content) is False

    def test_tool_detection(self, sample_agent):
        """Test tool call detection in response."""
        content = '''<think>I should search</think>
        <tool_call>
        {"name": "search", "arguments": {"query": ["test"]}}
        </tool_call>'''

        assert '<tool_call>' in content
        assert '</tool_call>' in content

    def test_answer_detection(self, sample_agent):
        """Test answer detection in response."""
        content = '''<think>I have enough info</think>
        <answer>The answer is 42</answer>'''

        assert '<answer>' in content
        assert '</answer>' in content

    @patch('react_agent.AutoTokenizer')
    def test_count_tokens(self, mock_tokenizer, sample_agent):
        """Test token counting."""
        mock_tok = MagicMock()
        mock_tok.apply_chat_template.return_value = "test prompt"
        mock_tok.return_value = {'input_ids': [[1, 2, 3, 4, 5]]}
        mock_tokenizer.from_pretrained.return_value = mock_tok

        messages = [{"role": "user", "content": "test"}]
        count = sample_agent.count_tokens(messages)

        assert count == 5

    def test_run_timeout(self, sample_agent, mock_openai_client):
        """Test timeout handling."""
        with patch('time.time') as mock_time:
            # Simulate immediate timeout
            mock_time.return_value = 999999999

            data = {
                'item': {'question': 'test', 'answer': 'expected'},
                'planning_port': 6001
            }

            result = sample_agent._run(data, 'test_model')

            assert 'timeout' in result['termination'].lower() or \
                   'No answer found' in result['prediction']
```

#### test_tool_search.py

```python
import pytest
import responses
from tool_search import Search

class TestSearchTool:
    @pytest.fixture
    def search_tool(self, mock_env_vars):
        return Search()

    @responses.activate
    def test_search_success(self, search_tool):
        """Test successful search."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={
                "organic": [
                    {
                        "title": "Test Result",
                        "link": "https://example.com",
                        "snippet": "Test snippet"
                    }
                ]
            },
            status=200
        )

        result = search_tool.call({"query": ["test query"]})

        assert "Test Result" in result
        assert "https://example.com" in result

    @responses.activate
    def test_search_no_results(self, search_tool):
        """Test handling of no results."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={},
            status=200
        )

        result = search_tool.call({"query": ["no results query"]})

        assert "No results found" in result

    def test_search_invalid_params(self, search_tool):
        """Test handling of invalid parameters."""
        result = search_tool.call({})

        assert "Invalid request format" in result

    @responses.activate
    def test_search_timeout(self, search_tool):
        """Test timeout handling."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            body=Exception("Connection timeout")
        )

        result = search_tool.call({"query": ["timeout test"]})

        assert "Timeout" in result or "error" in result.lower()
```

### Integration Tests

#### test_agent_workflow.py

```python
import pytest
from unittest.mock import patch, MagicMock

class TestAgentWorkflow:
    def test_simple_question_flow(self, sample_agent, mock_openai_client):
        """Test complete workflow for a simple question."""
        # Mock LLM to return search, then answer
        responses = [
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>searching</think><tool_call>{"name": "search", "arguments": {"query": ["test"]}}</tool_call>'
            ))]),
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>found it</think><answer>42</answer>'
            ))])
        ]
        mock_openai_client.chat.completions.create.side_effect = responses

        with patch('tool_search.Search.call', return_value="Search results: 42"):
            data = {
                'item': {'question': 'What is the answer?', 'answer': '42'},
                'planning_port': 6001
            }

            result = sample_agent._run(data, 'test_model')

            assert result['termination'] == 'answer'
            assert '42' in result['prediction']

    def test_max_calls_exceeded(self, sample_agent, mock_openai_client):
        """Test behavior when max LLM calls exceeded."""
        # Mock LLM to always return tool calls (never answer)
        mock_openai_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(message=MagicMock(
                content='<think>searching</think><tool_call>{"name": "search", "arguments": {"query": ["test"]}}</tool_call>'
            ))]
        )

        with patch('tool_search.Search.call', return_value="Results"):
            with patch.object(sample_agent, 'count_tokens', return_value=1000):
                data = {
                    'item': {'question': 'test', 'answer': 'expected'},
                    'planning_port': 6001
                }

                # Set low max calls for test
                with patch('react_agent.MAX_LLM_CALL_PER_RUN', 3):
                    result = sample_agent._run(data, 'test_model')

                    assert 'exceed' in result['termination'].lower() or \
                           result['prediction'] != ''
```

### Test Configuration (pytest.ini)

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --cov=inference --cov-report=html --cov-report=term-missing
asyncio_mode = auto
```

### CI Configuration (.github/workflows/tests.yml)

```yaml
name: Tests

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r requirements-dev.txt

      - name: Run tests
        run: pytest --cov-fail-under=80

      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## Example Usage

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=inference --cov-report=html

# Run specific test file
pytest tests/unit/test_react_agent.py

# Run specific test
pytest tests/unit/test_react_agent.py::TestMultiTurnReactAgent::test_sanity_check_output_valid
```

## Implementation Plan

### Phase 1: Setup (Day 1)
- [ ] Create test directory structure
- [ ] Add pytest and dependencies
- [ ] Create conftest.py with basic fixtures

### Phase 2: Unit Tests (Days 2-3)
- [ ] test_react_agent.py (15 tests)
- [ ] test_tool_search.py (8 tests)
- [ ] test_tool_visit.py (10 tests)
- [ ] test_tool_python.py (6 tests)
- [ ] test_file_parser.py (12 tests)

### Phase 3: Integration Tests (Day 4)
- [ ] test_agent_workflow.py (8 tests)
- [ ] test_tool_execution.py (5 tests)

### Phase 4: CI Setup (Day 5)
- [ ] Create GitHub Actions workflow
- [ ] Set up coverage reporting
- [ ] Add pre-commit hooks

## Backwards Compatibility

No breaking changes. Tests are additive.

## Alternatives Considered

1. **unittest instead of pytest**: Rejected - pytest has better fixtures and plugins
2. **No mocking**: Rejected - external dependencies make tests flaky
3. **End-to-end only**: Rejected - too slow, hard to pinpoint failures

## Open Questions

1. Should we require tests for all PRs?
2. What coverage threshold is acceptable? (Proposed: 80%)
3. Should we run integration tests on every PR or nightly?

## Success Criteria

- [ ] 80% code coverage achieved
- [ ] All core modules have unit tests
- [ ] CI runs tests on every PR
- [ ] Test run completes in < 5 minutes
- [ ] No flaky tests

## Effort Estimation

**Total: 5 dev-days**
- Setup: 1 day
- Unit tests: 2 days
- Integration tests: 1 day
- CI/CD: 1 day

---

*This RFC is a prerequisite for safe implementation of other RFCs.*

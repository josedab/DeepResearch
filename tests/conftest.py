"""
Shared pytest fixtures for DeepResearch tests.
"""
import pytest
import sys
import os
from unittest.mock import MagicMock, patch

# Add inference directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'inference'))


@pytest.fixture
def mock_env_vars():
    """Set up required environment variables for testing."""
    env_vars = {
        'SERPER_KEY_ID': 'test_serper_key',
        'JINA_API_KEYS': 'test_jina_key_1,test_jina_key_2',
        'API_KEY': 'test_api_key',
        'API_BASE': 'http://test-api.local',
        'MODEL_PATH': '/tmp/test_model',
        'SUMMARY_MODEL_NAME': 'test-summary-model',
        'MAX_LLM_CALL_PER_RUN': '100',
        'VISIT_SERVER_TIMEOUT': '200',
        'WEBCONTENT_MAXLENGTH': '150000',
        'USE_IDP': 'False',
    }
    with patch.dict(os.environ, env_vars):
        yield env_vars


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client for LLM calls."""
    with patch('openai.OpenAI') as mock:
        client = MagicMock()
        mock.return_value = client

        # Set up default response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '<think>test</think><answer>test answer</answer>'
        client.chat.completions.create.return_value = mock_response

        yield client


@pytest.fixture
def mock_tokenizer():
    """Mock AutoTokenizer for token counting."""
    with patch('transformers.AutoTokenizer') as mock:
        tokenizer = MagicMock()
        mock.from_pretrained.return_value = tokenizer

        # Set up default behavior
        tokenizer.apply_chat_template.return_value = "test prompt"
        tokenizer.return_value = {'input_ids': [[1, 2, 3, 4, 5]]}

        yield tokenizer


@pytest.fixture
def mock_tiktoken():
    """Mock tiktoken for token counting in visit tool."""
    with patch('tiktoken.get_encoding') as mock:
        encoding = MagicMock()
        mock.return_value = encoding

        # Set up default behavior - encode returns token list
        encoding.encode.return_value = list(range(100))
        encoding.decode.return_value = "decoded text"

        yield encoding


@pytest.fixture
def sample_agent(mock_env_vars, mock_openai_client, mock_tokenizer):
    """Create a test agent instance."""
    with patch('react_agent.OpenAI', return_value=mock_openai_client):
        with patch('transformers.AutoTokenizer.from_pretrained', return_value=mock_tokenizer):
            from react_agent import MultiTurnReactAgent

            llm_cfg = {
                'model': '/tmp/test_model',
                'generate_cfg': {
                    'temperature': 0.6,
                    'top_p': 0.95,
                    'presence_penalty': 1.1
                }
            }
            agent = MultiTurnReactAgent(llm=llm_cfg)
            agent._openai_client = mock_openai_client
            yield agent


@pytest.fixture
def sample_search_tool(mock_env_vars):
    """Create a test Search tool instance."""
    from tool_search import Search
    return Search()


@pytest.fixture
def sample_visit_tool(mock_env_vars, mock_tiktoken):
    """Create a test Visit tool instance."""
    from tool_visit import Visit
    return Visit()


@pytest.fixture
def sample_python_tool(mock_env_vars):
    """Create a test PythonInterpreter tool instance."""
    from tool_python import PythonInterpreter
    return PythonInterpreter()


@pytest.fixture
def sample_file_parser(mock_env_vars):
    """Create a test FileParser tool instance."""
    with patch('file_tools.file_parser.Storage'):
        from file_tools.file_parser import SingleFileParser
        return SingleFileParser()


@pytest.fixture
def sample_scholar_tool(mock_env_vars):
    """Create a test Scholar tool instance."""
    from tool_scholar import Scholar
    return Scholar()


@pytest.fixture
def sample_question_data():
    """Sample question data for agent tests."""
    return {
        'item': {
            'question': 'What is the capital of France?',
            'answer': 'Paris'
        },
        'planning_port': 6001
    }


@pytest.fixture
def mock_serper_response():
    """Sample Serper API response."""
    return {
        "organic": [
            {
                "title": "Test Result 1",
                "link": "https://example.com/1",
                "snippet": "Test snippet 1",
                "date": "2024-01-01"
            },
            {
                "title": "Test Result 2",
                "link": "https://example.com/2",
                "snippet": "Test snippet 2",
                "date": "2024-01-02"
            }
        ]
    }


@pytest.fixture
def mock_jina_response():
    """Sample Jina API response."""
    return """
    # Test Page Title

    This is the content of the test page. It contains relevant information
    about the topic being searched.

    ## Section 1
    Important details here.

    ## Section 2
    More information here.
    """


@pytest.fixture
def sample_llm_response_with_search():
    """Sample LLM response with a search tool call."""
    return '''<think>I need to search for information about this topic.</think>
<tool_call>
{"name": "search", "arguments": {"query": ["test query"]}}
</tool_call>'''


@pytest.fixture
def sample_llm_response_with_answer():
    """Sample LLM response with an answer."""
    return '''<think>I have found the answer to the question.</think>
<answer>The answer is 42.</answer>'''


@pytest.fixture
def sample_llm_response_with_python():
    """Sample LLM response with Python code execution."""
    return '''<think>I need to calculate something.</think>
<tool_call>
{"name": "PythonInterpreter", "arguments": {"code": "<code>print(2 + 2)</code>"}}
</tool_call>'''


@pytest.fixture
def sample_messages():
    """Sample message history for agent tests."""
    return [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is the capital of France?"}
    ]


@pytest.fixture
def mock_sandbox_response():
    """Mock response from sandbox_fusion."""
    return MagicMock(
        status='Success',
        run_result=MagicMock(
            stdout='4\n',
            stderr=''
        )
    )


@pytest.fixture
def temp_test_file(tmp_path):
    """Create a temporary test file."""
    test_file = tmp_path / "test_file.txt"
    test_file.write_text("This is test content for file parsing.")
    return str(test_file)


@pytest.fixture
def temp_csv_file(tmp_path):
    """Create a temporary CSV file."""
    csv_file = tmp_path / "test_data.csv"
    csv_file.write_text("name,age,city\nAlice,30,NYC\nBob,25,LA")
    return str(csv_file)


# Async fixtures for integration tests
@pytest.fixture
def event_loop():
    """Create event loop for async tests."""
    import asyncio
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

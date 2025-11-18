"""
Mock data for testing DeepResearch components.
"""

# Sample tool call responses
SAMPLE_TOOL_CALLS = {
    'search': {
        'name': 'search',
        'arguments': {
            'query': ['test query']
        }
    },
    'visit': {
        'name': 'visit',
        'arguments': {
            'url': 'https://example.com',
            'goal': 'Extract relevant information'
        }
    },
    'python': {
        'name': 'PythonInterpreter',
        'arguments': {
            'code': '<code>print(2 + 2)</code>'
        }
    },
    'scholar': {
        'name': 'google_scholar',
        'arguments': {
            'query': ['machine learning']
        }
    },
    'parse_file': {
        'name': 'parse_file',
        'arguments': {
            'files': ['test.pdf']
        }
    }
}

# Sample API responses
SAMPLE_SERPER_RESPONSE = {
    "organic": [
        {
            "title": "Python Programming Guide",
            "link": "https://python.org/guide",
            "snippet": "Learn Python programming from basics to advanced topics.",
            "date": "2024-01-15",
            "source": "python.org"
        },
        {
            "title": "Python Tutorial",
            "link": "https://docs.python.org/tutorial",
            "snippet": "Official Python tutorial for beginners.",
            "date": "2024-01-10",
            "source": "docs.python.org"
        }
    ]
}

SAMPLE_SCHOLAR_RESPONSE = {
    "organic": [
        {
            "title": "Deep Learning for NLP",
            "link": "https://arxiv.org/paper1",
            "snippet": "A comprehensive survey of deep learning methods.",
            "publicationInfo": "NeurIPS 2023",
            "year": "2023",
            "citedBy": 150
        }
    ]
}

SAMPLE_JINA_RESPONSE = """
# Test Article Title

This is a sample article content retrieved via Jina.

## Introduction
Introduction text here with relevant information.

## Main Content
The main content of the article with details.

## Conclusion
Summary of the article findings.
"""

# Sample LLM responses
SAMPLE_LLM_RESPONSES = {
    'with_search': '''<think>I need to search for information about this topic to provide an accurate answer.</think>
<tool_call>
{"name": "search", "arguments": {"query": ["what is machine learning"]}}
</tool_call>''',

    'with_visit': '''<think>I found some search results. Let me visit one of these URLs to get more details.</think>
<tool_call>
{"name": "visit", "arguments": {"url": "https://example.com/article", "goal": "Extract information about machine learning"}}
</tool_call>''',

    'with_python': '''<think>I need to calculate this mathematically.</think>
<tool_call>
{"name": "PythonInterpreter", "arguments": {"code": "<code>result = sum([1, 2, 3, 4, 5])\nprint(f'Sum: {result}')</code>"}}
</tool_call>''',

    'with_answer': '''<think>I have gathered enough information to answer the question accurately.</think>
<answer>Machine learning is a subset of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed.</answer>''',

    'invalid_no_think': '''<answer>This response is missing the think tags.</answer>''',

    'invalid_no_closing_think': '''<think>This response has unclosed think tags
<answer>Invalid response</answer>''',

    'with_multiple_tools': '''<think>I need to search and also check a scholarly article.</think>
<tool_call>
{"name": "search", "arguments": {"query": ["neural networks"]}}
</tool_call>
<tool_call>
{"name": "google_scholar", "arguments": {"query": ["neural network survey"]}}
</tool_call>'''
}

# Sample file content
SAMPLE_FILE_CONTENT = {
    'txt': "This is a sample text file content.\nIt has multiple lines.\nFor testing purposes.",
    'csv': "name,age,city\nAlice,30,New York\nBob,25,Los Angeles\nCharlie,35,Chicago",
    'html': """<!DOCTYPE html>
<html>
<head><title>Test Page</title></head>
<body>
<h1>Test Heading</h1>
<p>This is a test paragraph.</p>
</body>
</html>"""
}

# Sample agent run data
SAMPLE_AGENT_DATA = {
    'simple_question': {
        'item': {
            'question': 'What is 2 + 2?',
            'answer': '4'
        },
        'planning_port': 6001
    },
    'search_question': {
        'item': {
            'question': 'What is the capital of France?',
            'answer': 'Paris'
        },
        'planning_port': 6001
    },
    'complex_question': {
        'item': {
            'question': 'Explain the process of photosynthesis and its importance to life on Earth.',
            'answer': 'Photosynthesis is the process by which plants convert light energy to chemical energy.'
        },
        'planning_port': 6001
    }
}

# Sample parsed file results
SAMPLE_PARSED_FILE = [
    {
        'page_num': 1,
        'content': [
            {'text': 'This is page 1 content', 'type': 'text'},
            {'text': 'More content on page 1', 'type': 'text'}
        ]
    },
    {
        'page_num': 2,
        'content': [
            {'text': 'This is page 2 content', 'type': 'text'}
        ]
    }
]

# Sample error messages
SAMPLE_ERRORS = {
    'timeout': '[Error] Request timed out after 150 seconds.',
    'api_error': '[Error] API returned status code 500: Internal Server Error',
    'invalid_params': 'Invalid request format: Missing required parameter',
    'no_results': 'No results found for query',
    'file_not_found': '[FileParser Error] File not found: test.pdf'
}

# Sample token counts
SAMPLE_TOKEN_COUNTS = {
    'short': 50,
    'medium': 500,
    'long': 5000,
    'very_long': 50000,
    'over_limit': 120000  # Over the 110K token limit
}

# Constants matching the actual codebase
MAX_LLM_CALL_PER_RUN = 100
MAX_TOKENS = 110 * 1024  # 112,640 tokens
TIME_LIMIT = 150 * 60  # 150 minutes in seconds
VISIT_TIMEOUT = 200
WEBCONTENT_MAXLENGTH = 150000

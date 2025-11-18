# File Parser Tool

Document parsing for various file formats.

## Overview

The FileParser tool extracts content from documents including PDF, DOCX, PPTX, spreadsheets, and multimedia files.

## API Reference

::: tool_file.FileParser
    options:
      members:
        - call
      show_root_heading: true
      show_source: true

## Supported Formats

### Documents

| Format | Extension | Description |
|--------|-----------|-------------|
| PDF | `.pdf` | Portable Document Format |
| Word | `.docx`, `.doc` | Microsoft Word |
| PowerPoint | `.pptx` | Microsoft PowerPoint |
| Text | `.txt` | Plain text |
| HTML | `.html` | Web pages |
| XML | `.xml` | Structured data |

### Data Files

| Format | Extension | Description |
|--------|-----------|-------------|
| CSV | `.csv` | Comma-separated values |
| TSV | `.tsv` | Tab-separated values |
| Excel | `.xlsx`, `.xls` | Microsoft Excel |

### Multimedia

| Format | Extension | Description |
|--------|-----------|-------------|
| Video | `.mp4`, `.mov`, `.avi`, `.mkv`, `.webm` | Video files |
| Audio | `.mp3`, `.wav`, `.aac`, `.ogg`, `.flac` | Audio files |

### Archives

| Format | Extension | Description |
|--------|-----------|-------------|
| ZIP | `.zip` | Compressed archives |

## Usage Examples

### Basic Usage

```python
from tool_file import FileParser
import asyncio

parser = FileParser()

async def parse_files():
    result = await parser.call(
        {"files": ["report.pdf"]},
        file_root_path="./eval_data/file_corpus"
    )
    return result

result = asyncio.run(parse_files())
print(result)
```

### Multiple Files

```python
async def parse_multiple():
    result = await parser.call(
        {"files": ["document.pdf", "data.xlsx", "notes.txt"]},
        file_root_path="./eval_data/file_corpus"
    )
    return result
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DASHSCOPE_API_KEY` | DashScope API for IDP | For advanced parsing |

### File Organization

```
project_root/
├── eval_data/
│   └── file_corpus/
│       ├── report.pdf
│       ├── data.xlsx
│       └── presentation.pptx
```

## Agent Usage

When calling from the agent, prepend filenames to the question:

```json
{
  "question": "(Uploaded 1 file: ['report.pdf'])\n\nWhat are the key findings?",
  "answer": ""
}
```

## Response Format

```
File token number: 1234
File content:

# File: report.pdf
[Extracted content from PDF]

# File: data.xlsx
[Extracted content from Excel]
```

## Processing Pipeline

1. **Path Resolution**: Resolve relative/absolute paths
2. **Type Detection**: Determine file format
3. **Parsing**: Extract content using appropriate parser
4. **Compression**: Reduce if exceeding token limits
5. **Return**: Formatted results

## Token Limits

- Results truncated to 30,000 characters
- Large files automatically compressed
- Uses `DEFAULT_MAX_INPUT_TOKENS` threshold

## Error Handling

| Error | Cause | Solution |
|-------|-------|----------|
| File not found | Invalid path | Check file_root_path |
| Parse error | Unsupported format | Convert to supported format |
| Token overflow | Very large file | Content is compressed |

## Multimedia Processing

Audio and video files (`.mp3`, etc.) are processed by `VideoAgent`:

- Extracts frames from video
- Transcribes audio content
- Returns structured analysis

## See Also

- [Tools Overview](index.md)
- [file_tools/file_parser.py](https://github.com/Alibaba-NLP/DeepResearch/blob/main/inference/file_tools/file_parser.py) - Low-level parser

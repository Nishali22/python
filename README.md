# Resume-Based Q&A System using LLMs

A sophisticated Resume Q&A System that uses LlamaIndex, OpenAI's LLM, and FastAPI to answer questions based on resume content. The system ensures responses are grounded strictly in the provided resume data without hallucination.

## Features

- **Document Processing**: Uses LlamaIndex to process and embed resume content
- **Vector Search**: Implements ChromaDB for efficient similarity search
- **LLM Integration**: Leverages OpenAI's GPT-3.5-turbo for response generation
- **RESTful API**: FastAPI-based endpoint for querying resume data
- **Prompt Engineering**: Custom prompts to ensure accurate, grounded responses
- **No Hallucination**: Responses are strictly based on resume content

## Architecture

```
Resume Data → LlamaIndex → Vector Store (ChromaDB) → Query Engine → LLM → Response
```

## Prerequisites

- Python 3.8+
- OpenAI API Key
- Git

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd resume-qa-system
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   # Copy the example environment file
   cp env_example.txt .env
   
   # Edit .env and add your OpenAI API key
   OPENAI_API_KEY=your_openai_api_key_here
   ```

5. **Update resume data**
   - Edit `resume_data.txt` with your actual resume content
   - The system will automatically process and index this data

## Usage

### Starting the Server

```bash
python resume_qa_system.py
```

The server will start on `http://localhost:8000`

### API Endpoints

#### 1. Health Check
```bash
GET http://localhost:8000/health
```

#### 2. Query Resume
```bash
POST http://localhost:8000/query
Content-Type: application/json

{
  "query": "Tell me about yourself"
}
```

### Example Usage

#### Using curl:
```bash
curl -X POST "http://localhost:8000/query" \
     -H "Content-Type: application/json" \
     -d '{"query": "What is your experience with machine learning?"}'
```

#### Using Python requests:
```python
import requests

response = requests.post(
    "http://localhost:8000/query",
    json={"query": "Tell me about yourself"}
)
print(response.json())
```

### Sample Queries

- "Tell me about yourself"
- "What is your experience with machine learning?"
- "What programming languages do you know?"
- "What projects have you worked on?"
- "What is your educational background?"
- "What certifications do you have?"

## Testing

Run the test script to verify the system:

```bash
python test_system.py
```

This will test various sample queries and display the responses.

## Project Structure

```
resume-qa-system/
├── resume_qa_system.py      # Main FastAPI application
├── resume_data.txt          # Resume content (update with your data)
├── test_system.py           # Test script
├── requirements.txt         # Python dependencies
├── env_example.txt          # Environment variables template
├── README.md               # This file
└── chroma_db/              # Vector database (created automatically)
```

## Configuration

### Environment Variables

- `OPENAI_API_KEY`: Your OpenAI API key (required)

### Customization

1. **Resume Data**: Update `resume_data.txt` with your resume content
2. **LLM Model**: Change the model in `resume_qa_system.py` (line 45)
3. **Embedding Model**: Modify the embedding model (line 52)
4. **Vector Store**: The system uses ChromaDB by default

## Technical Details

### LlamaIndex Integration
- Uses LlamaIndex for document processing and retrieval
- Implements custom prompt templates for accurate responses
- Configures similarity search with top-k retrieval

### Vector Store
- ChromaDB for persistent vector storage
- Automatic embedding generation using OpenAI's text-embedding-ada-002
- Efficient similarity search for relevant content retrieval

### Prompt Engineering
The system uses a carefully crafted prompt to ensure:
- Responses are grounded in resume content only
- No hallucination or made-up information
- Professional and accurate answers
- Clear instructions for the LLM

### API Design
- RESTful API with FastAPI
- JSON request/response format
- Proper error handling and logging
- Health check endpoint for monitoring

## Troubleshooting

### Common Issues

1. **OpenAI API Key Error**
   - Ensure your API key is correctly set in the `.env` file
   - Verify the API key has sufficient credits

2. **ChromaDB Issues**
   - Delete the `chroma_db` folder and restart the application
   - Ensure write permissions in the project directory

3. **Import Errors**
   - Make sure all dependencies are installed: `pip install -r requirements.txt`
   - Check Python version compatibility

4. **Memory Issues**
   - For large resumes, consider chunking the content
   - Monitor system resources during indexing

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is open source and available under the MIT License.

## Future Enhancements

- Support for multiple resume formats (PDF, DOCX)
- Web interface for easier interaction
- Support for multiple LLM providers (Gemini, Claude)
- Advanced query processing and intent recognition
- Resume comparison and analysis features
- Integration with job boards and ATS systems

# Setup Instructions for Resume Q&A System

## Quick Start

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up Environment**
   ```bash
   # Copy the example environment file
   copy env_example.txt .env
   
   # Edit .env and add your OpenAI API key
   # OPENAI_API_KEY=your_openai_api_key_here
   ```

3. **Update Resume Data**
   - Edit `resume_data.txt` with your actual resume content
   - The system will automatically process this data

4. **Start the Server**
   ```bash
   python start_server.py
   ```
   Or directly:
   ```bash
   python resume_qa_system.py
   ```

5. **Test the System**
   ```bash
   python test_system.py
   ```

## API Usage

### Using curl:
```bash
curl -X POST "http://localhost:8000/query" \
     -H "Content-Type: application/json" \
     -d '{"query": "Tell me about yourself"}'
```

### Using Python:
```python
import requests

response = requests.post(
    "http://localhost:8000/query",
    json={"query": "What is your experience with machine learning?"}
)
print(response.json())
```

## GitHub Repository Setup

To push this code to GitHub:

1. **Create a new repository on GitHub**
   - Go to https://github.com/new
   - Name it "resume-qa-system" or similar
   - Don't initialize with README (we already have one)

2. **Add remote and push**
   ```bash
   git remote add origin https://github.com/YOUR_USERNAME/resume-qa-system.git
   git branch -M main
   git push -u origin main
   ```

3. **Replace YOUR_USERNAME with your actual GitHub username**

## Features Implemented

✅ **LlamaIndex Integration**: Document processing and embedding
✅ **Vector Store**: ChromaDB for similarity search
✅ **LLM Integration**: OpenAI GPT-3.5-turbo
✅ **FastAPI**: RESTful API with POST endpoint
✅ **Prompt Engineering**: Custom prompts for accurate responses
✅ **No Hallucination**: Responses grounded in resume content only
✅ **Testing**: Comprehensive test suite
✅ **Documentation**: Complete README and setup instructions

## Sample Output

Input:
```json
{
  "query": "Tell me about yourself"
}
```

Output:
```json
{
  "query": "Tell me about yourself",
  "response": "I am a Machine Learning Engineer with 3+ years of experience specializing in building scalable AI solutions. My work includes projects on healthcare transcription, generative AI, LLM fine-tuning, and deployment using FastAPI and GCP."
}
```

## Troubleshooting

- **OpenAI API Key**: Make sure it's set in `.env` file
- **Dependencies**: Run `pip install -r requirements.txt`
- **Port 8000**: Make sure port 8000 is available
- **Resume Data**: Ensure `resume_data.txt` contains your resume content

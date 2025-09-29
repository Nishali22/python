import requests
import json
import time

def test_resume_qa_system():
    """Test the Resume Q&A System with sample queries"""
    
    base_url = "http://localhost:8000"
    
    # Test queries
    test_queries = [
        "Tell me about yourself",
        "What is your experience with machine learning?",
        "What programming languages do you know?",
        "What is your current position?",
        "What projects have you worked on?",
        "What certifications do you have?",
        "What is your educational background?",
        "What cloud platforms have you worked with?",
        "Tell me about your healthcare AI project",
        "What is your experience with FastAPI?"
    ]
    
    print("Testing Resume Q&A System...")
    print("=" * 50)
    
    # Wait for server to start
    print("Waiting for server to start...")
    time.sleep(5)
    
    # Test health endpoint
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✓ Health check passed")
            print(f"  Status: {response.json()}")
        else:
            print("✗ Health check failed")
            return
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to server. Make sure it's running on port 8000")
        return
    
    print("\nTesting sample queries:")
    print("-" * 30)
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{i}. Query: {query}")
        
        try:
            response = requests.post(
                f"{base_url}/query",
                json={"query": query},
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"   Response: {result['response']}")
            else:
                print(f"   Error: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"   Exception: {str(e)}")
    
    print("\n" + "=" * 50)
    print("Testing completed!")

if __name__ == "__main__":
    test_resume_qa_system()

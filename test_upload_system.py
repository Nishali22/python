import requests
import json
import time
import os
from pathlib import Path

def test_upload_system():
    """Test the Resume Q&A System with upload functionality"""
    
    base_url = "http://localhost:8000"
    
    print("Testing Resume Q&A System with Upload Functionality...")
    print("=" * 60)
    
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
    
    # Test 1: Upload a text resume
    print("\n" + "=" * 60)
    print("TEST 1: Upload Text Resume")
    print("-" * 30)
    
    # Create a sample resume text file
    sample_resume = """John Smith
Software Engineer
Email: john.smith@email.com | Phone: (555) 123-4567

PROFESSIONAL SUMMARY
I am a Software Engineer with 5+ years of experience in full-stack development, specializing in Python, JavaScript, and cloud technologies. I have extensive experience in building scalable web applications and working with modern frameworks.

TECHNICAL SKILLS
Programming Languages: Python, JavaScript, Java, C++
Frameworks: Django, Flask, React, Node.js, FastAPI
Cloud Platforms: AWS, Google Cloud Platform, Azure
Databases: PostgreSQL, MongoDB, Redis
Tools: Docker, Kubernetes, Git, Jenkins

EXPERIENCE
Senior Software Engineer | TechCorp | 2020 - Present
• Developed and maintained web applications using Python and Django
• Built RESTful APIs using FastAPI and Flask
• Implemented CI/CD pipelines using Jenkins and Docker
• Led a team of 3 developers on multiple projects

Software Engineer | StartupXYZ | 2018 - 2020
• Created full-stack web applications using React and Node.js
• Worked with cloud services on AWS
• Implemented automated testing and deployment processes

EDUCATION
Bachelor of Science in Computer Science | University of Technology | 2014 - 2018

PROJECTS
E-commerce Platform: Built a complete e-commerce solution using Django and React
Cloud Migration: Migrated legacy applications to AWS cloud infrastructure
API Gateway: Developed a microservices API gateway using FastAPI
"""
    
    # Save sample resume to file
    with open("sample_resume.txt", "w", encoding="utf-8") as f:
        f.write(sample_resume)
    
    # Upload the resume
    try:
        with open("sample_resume.txt", "rb") as f:
            files = {"file": ("sample_resume.txt", f, "text/plain")}
            response = requests.post(f"{base_url}/upload", files=files)
        
        if response.status_code == 200:
            upload_result = response.json()
            print(f"✓ Resume uploaded successfully")
            print(f"  Resume ID: {upload_result['resume_id']}")
            print(f"  Filename: {upload_result['filename']}")
            print(f"  File Size: {upload_result['file_size']} bytes")
            resume_id = upload_result['resume_id']
        else:
            print(f"✗ Upload failed: {response.status_code} - {response.text}")
            return
    except Exception as e:
        print(f"✗ Upload error: {str(e)}")
        return
    
    # Test 2: List uploaded resumes
    print("\n" + "=" * 60)
    print("TEST 2: List Uploaded Resumes")
    print("-" * 30)
    
    try:
        response = requests.get(f"{base_url}/resumes")
        if response.status_code == 200:
            resumes = response.json()
            print(f"✓ Found {len(resumes)} uploaded resume(s)")
            for resume in resumes:
                print(f"  - {resume['filename']} (ID: {resume['resume_id']})")
        else:
            print(f"✗ Failed to list resumes: {response.status_code}")
    except Exception as e:
        print(f"✗ Error listing resumes: {str(e)}")
    
    # Test 3: Query the uploaded resume
    print("\n" + "=" * 60)
    print("TEST 3: Query Uploaded Resume")
    print("-" * 30)
    
    test_queries = [
        "Tell me about yourself",
        "What is your experience with Python?",
        "What frameworks do you know?",
        "What is your current position?",
        "What projects have you worked on?",
        "What is your educational background?",
        "What cloud platforms have you worked with?"
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{i}. Query: {query}")
        
        try:
            response = requests.post(
                f"{base_url}/query",
                json={"query": query, "resume_id": resume_id},
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"   Response: {result['response']}")
            else:
                print(f"   Error: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"   Exception: {str(e)}")
    
    # Test 4: Test query without resume_id (should use first available)
    print("\n" + "=" * 60)
    print("TEST 4: Query Without Resume ID")
    print("-" * 30)
    
    try:
        response = requests.post(
            f"{base_url}/query",
            json={"query": "What programming languages do you know?"},
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✓ Query successful")
            print(f"  Query: {result['query']}")
            print(f"  Response: {result['response']}")
            print(f"  Resume ID used: {result.get('resume_id', 'Not specified')}")
        else:
            print(f"✗ Query failed: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"✗ Query error: {str(e)}")
    
    # Test 5: Test error handling
    print("\n" + "=" * 60)
    print("TEST 5: Error Handling")
    print("-" * 30)
    
    # Test query with non-existent resume ID
    try:
        response = requests.post(
            f"{base_url}/query",
            json={"query": "Test query", "resume_id": "non-existent-id"},
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 404:
            print("✓ Correctly handled non-existent resume ID")
        else:
            print(f"✗ Unexpected response: {response.status_code}")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    # Test 6: Upload unsupported file type
    print("\n" + "=" * 60)
    print("TEST 6: Upload Unsupported File Type")
    print("-" * 30)
    
    try:
        # Create a dummy file with unsupported extension
        with open("test_file.xyz", "w") as f:
            f.write("This is a test file")
        
        with open("test_file.xyz", "rb") as f:
            files = {"file": ("test_file.xyz", f, "application/octet-stream")}
            response = requests.post(f"{base_url}/upload", files=files)
        
        if response.status_code == 400:
            print("✓ Correctly rejected unsupported file type")
        else:
            print(f"✗ Unexpected response: {response.status_code}")
        
        # Clean up
        os.remove("test_file.xyz")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    # Test 7: Delete resume
    print("\n" + "=" * 60)
    print("TEST 7: Delete Resume")
    print("-" * 30)
    
    try:
        response = requests.delete(f"{base_url}/resumes/{resume_id}")
        
        if response.status_code == 200:
            print("✓ Resume deleted successfully")
            
            # Verify it's deleted by trying to query it
            response = requests.post(
                f"{base_url}/query",
                json={"query": "Test query", "resume_id": resume_id},
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 404:
                print("✓ Resume successfully removed from system")
            else:
                print("✗ Resume still exists in system")
        else:
            print(f"✗ Delete failed: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"✗ Delete error: {str(e)}")
    
    # Clean up
    try:
        os.remove("sample_resume.txt")
    except:
        pass
    
    print("\n" + "=" * 60)
    print("Testing completed!")
    print("=" * 60)

if __name__ == "__main__":
    test_upload_system()

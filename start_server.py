#!/usr/bin/env python3
"""
Startup script for the Resume Q&A System
"""

import os
import sys
import subprocess
from pathlib import Path

def check_requirements():
    """Check if all requirements are met"""
    print("Checking requirements...")
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("❌ .env file not found!")
        print("Please copy env_example.txt to .env and add your OpenAI API key")
        return False
    
    # Check if resume_data.txt exists
    if not os.path.exists('resume_data.txt'):
        print("❌ resume_data.txt not found!")
        print("Please ensure your resume data is in resume_data.txt")
        return False
    
    # Check if requirements are installed
    try:
        import fastapi
        import llama_index
        import openai
        print("✅ All requirements satisfied")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False

def main():
    """Main startup function"""
    print("🚀 Starting Resume Q&A System...")
    print("=" * 50)
    
    if not check_requirements():
        sys.exit(1)
    
    print("\n📋 System Information:")
    print(f"   Python version: {sys.version}")
    print(f"   Working directory: {os.getcwd()}")
    
    print("\n🌐 Starting FastAPI server...")
    print("   Server will be available at: http://localhost:8000")
    print("   API documentation: http://localhost:8000/docs")
    print("   Health check: http://localhost:8000/health")
    print("\n   Press Ctrl+C to stop the server")
    print("=" * 50)
    
    try:
        # Start the server
        subprocess.run([sys.executable, "resume_qa_system.py"], check=True)
    except KeyboardInterrupt:
        print("\n\n👋 Server stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

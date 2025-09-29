#!/usr/bin/env python3
"""
Simple script to run the Resume Q&A System
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def check_api_key():
    """Check if OpenAI API key is set"""
    if not os.path.exists('.env'):
        print("❌ .env file not found!")
        print("Please create a .env file with your OpenAI API key:")
        print("OPENAI_API_KEY=sk-your-actual-api-key-here")
        return False
    
    with open('.env', 'r') as f:
        content = f.read()
        if 'sk-your-actual-api-key-here' in content or 'your_openai_api_key_here' in content:
            print("❌ Please set your actual OpenAI API key in .env file")
            print("Get your API key from: https://platform.openai.com/api-keys")
            return False
    
    print("✅ API key configuration looks good")
    return True

def start_server():
    """Start the FastAPI server"""
    print("🚀 Starting Resume Q&A System...")
    print("=" * 50)
    
    try:
        # Start the server
        process = subprocess.Popen([
            sys.executable, "resume_qa_system_upload.py"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        # Wait a bit for server to start
        time.sleep(5)
        
        # Check if process is still running
        if process.poll() is None:
            print("✅ Server started successfully!")
            print("📍 Server URL: http://localhost:8000")
            print("📚 API Docs: http://localhost:8000/docs")
            print("🌐 Web Interface: Open upload_interface.html in your browser")
            print("\nPress Ctrl+C to stop the server")
            
            try:
                process.wait()
            except KeyboardInterrupt:
                print("\n👋 Stopping server...")
                process.terminate()
                process.wait()
                print("✅ Server stopped")
        else:
            stdout, stderr = process.communicate()
            print("❌ Server failed to start!")
            print("Error output:")
            print(stderr)
            return False
            
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        return False
    
    return True

def main():
    """Main function"""
    print("Resume Q&A System - Startup Helper")
    print("=" * 40)
    
    # Check API key
    if not check_api_key():
        return
    
    # Start server
    start_server()

if __name__ == "__main__":
    main()

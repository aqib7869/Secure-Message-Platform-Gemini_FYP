#!/usr/bin/env python3
import os
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

# Get API key
api_key = os.getenv('GEMINI_API_KEY')
print(f"API Key loaded: {'Yes' if api_key else 'No'}")

if api_key:
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        response = model.generate_content("Say 'Hello, AI is working!'")
        print(f"Response: {response.text}")
        print("[OK] Gemini AI is working correctly!")
        
    except Exception as e:
        print(f"[ERROR] {e}")
else:
    print("[ERROR] No API key found in environment")
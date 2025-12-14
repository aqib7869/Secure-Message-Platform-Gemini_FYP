# app/gemini_client.py
import google.generativeai as genai
import os
from flask import current_app

class GeminiClient:
    def __init__(self):
        self.api_key = current_app.config.get('GEMINI_API_KEY')
        self.model = None
        self.is_configured = False
        
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-2.5-flash')
                self.is_configured = True
            except Exception as e:
                current_app.logger.error(f"Gemini configuration error: {str(e)}")
                self.is_configured = False
    
    def is_available(self):
        """Check if Gemini AI is available"""
        return self.is_configured and self.model is not None
    
    def generate_content(self, prompt, max_tokens=1000):
        """Generate content using Gemini AI"""
        if not self.is_available():
            return None
        
        try:
            # Safety settings to avoid harmful content
            safety_settings = [
                {
                    "category": "HARM_CATEGORY_HARASSMENT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_HATE_SPEECH",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                }
            ]
            
            # Generation configuration
            generation_config = {
                "temperature": 0.7,
                "top_p": 0.8,
                "top_k": 40,
                "max_output_tokens": max_tokens,
            }
            
            response = self.model.generate_content(
                prompt,
                generation_config=generation_config,
                safety_settings=safety_settings
            )
            
            if response and response.text:
                return response.text.strip()
            else:
                current_app.logger.warning("Empty response from Gemini AI")
                return None
                
        except Exception as e:
            current_app.logger.error(f"Gemini AI generation error: {str(e)}")
            return None
    
    def check_api_health(self):
        """Check if the API is working"""
        if not self.is_available():
            return False
        
        try:
            test_prompt = "Hello, please respond with 'OK' if you're working."
            response = self.generate_content(test_prompt, max_tokens=10)
            return response and 'OK' in response.upper()
        except Exception as e:
            current_app.logger.error(f"Gemini API health check failed: {str(e)}")
            return False
    
    def get_available_models(self):
        """Get list of available models (for future use)"""
        if not self.api_key:
            return []
        
        try:
            models = genai.list_models()
            return [model.name for model in models]
        except Exception as e:
            current_app.logger.error(f"Error fetching models: {str(e)}")
            return []
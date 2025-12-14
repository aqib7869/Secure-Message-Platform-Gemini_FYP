# app/ai_tool.py
from flask import Blueprint, render_template, request, jsonify, flash, current_app
from flask_login import login_required, current_user
from app.gemini_client import GeminiClient

ai_tool_bp = Blueprint('ai_tool', __name__)

def generate_template_content(prompt, writing_style, tone, length):
    """Generate template-based content when AI is not available"""
    
    # Length mappings
    length_map = {
        'short': 'brief',
        'medium': 'detailed', 
        'long': 'comprehensive'
    }
    
    # Style and tone combinations
    if writing_style == 'professional' and tone == 'formal':
        template = f"Dear [Recipient],\n\nI am writing to address {prompt.lower()}.\n\nThis {length_map.get(length, 'detailed')} communication aims to provide you with the necessary information regarding this matter.\n\nPlease feel free to contact me if you require any additional clarification.\n\nBest regards,\n[Your Name]"
    elif writing_style == 'casual' and tone == 'friendly':
        template = f"Hi there!\n\nHope you're doing well! I wanted to reach out about {prompt.lower()}.\n\nJust thought I'd share some {length_map.get(length, 'quick')} thoughts on this.\n\nLet me know what you think!\n\nCheers,\n[Your Name]"
    elif writing_style == 'technical':
        template = f"Subject: {prompt}\n\nOverview:\nThis document provides a {length_map.get(length, 'detailed')} analysis of {prompt.lower()}.\n\nKey Points:\n• [Point 1]\n• [Point 2]\n• [Point 3]\n\nConclusion:\n[Summary of findings]\n\nNext Steps:\n[Recommended actions]"
    else:
        # Default template
        template = f"Regarding: {prompt}\n\nI would like to discuss {prompt.lower()} in a {writing_style} manner with a {tone} tone.\n\nThis {length_map.get(length, 'standard')} message covers the main points that need to be addressed.\n\nPlease customize this template with your specific content.\n\nThank you for your attention."
    
    return template

@ai_tool_bp.route('/ai/write', methods=['GET', 'POST'])
@login_required
def ai_write():
    """AI-powered writing assistant"""
    if request.method == 'POST':
        prompt = request.form.get('prompt')
        writing_style = request.form.get('writing_style', 'professional')
        tone = request.form.get('tone', 'neutral')
        length = request.form.get('length', 'medium')
        
        if not prompt:
            flash('Please enter a writing prompt', 'error')
            return render_template('ai_write.html')
        
        try:
            gemini_client = GeminiClient()
            
            if not gemini_client.is_available():
                # Provide template-based content when API is not available
                result = generate_template_content(prompt, writing_style, tone, length)
                flash('Using template-based generation. Add GEMINI_API_KEY to .env for AI features.', 'info')
                return render_template('ai_write.html', 
                                    prompt=prompt,
                                    writing_style=writing_style,
                                    tone=tone,
                                    length=length,
                                    result=result,
                                    success=True)
            
            # Enhanced prompt engineering
            enhanced_prompt = f"""
            Write content with the following specifications:
            
            Original Prompt: {prompt}
            Writing Style: {writing_style}
            Tone: {tone}
            Length: {length}
            
            Please provide well-structured, engaging content that matches these requirements.
            """
            
            response = gemini_client.generate_content(enhanced_prompt)
            
            if response:
                return render_template('ai_write.html',
                                    prompt=prompt,
                                    writing_style=writing_style,
                                    tone=tone,
                                    length=length,
                                    result=response,
                                    success=True)
            else:
                flash('Failed to generate content. Please try again.', 'error')
                
        except Exception as e:
            current_app.logger.error(f"AI writing error: {str(e)}")
            flash('Error generating content. Please try again.', 'error')
    
    return render_template('ai_write.html')

@ai_tool_bp.route('/ai/suggest-reply', methods=['POST'])
@login_required
def suggest_reply():
    """Generate suggested replies for messages"""
    message_content = request.json.get('message_content')
    reply_style = request.json.get('style', 'professional')
    
    if not message_content:
        return jsonify({'error': 'Message content is required'}), 400
    
    try:
        gemini_client = GeminiClient()
        
        if not gemini_client.is_available():
            return jsonify({'error': 'AI features unavailable'}), 503
        
        prompt = f"""
        Based on the following message, generate 3 suggested replies in a {reply_style} tone:
        
        Message: {message_content}
        
        Please provide the replies as a JSON array with each reply having 'text' and 'tone' fields.
        """
        
        response = gemini_client.generate_content(prompt)
        
        if response:
            # Parse the response (this is simplified - you might want more robust parsing)
            suggestions = []
            lines = response.split('\n')
            for line in lines:
                line = line.strip()
                if line and not line.startswith('```'):
                    suggestions.append({
                        'text': line,
                        'tone': reply_style
                    })
                    if len(suggestions) >= 3:
                        break
            
            return jsonify({'suggestions': suggestions})
        else:
            return jsonify({'error': 'Failed to generate suggestions'}), 500
            
    except Exception as e:
        current_app.logger.error(f"AI reply suggestion error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@ai_tool_bp.route('/ai/summarize', methods=['POST'])
@login_required
def summarize_text():
    """Summarize long text content"""
    text_content = request.json.get('text_content')
    summary_length = request.json.get('length', 'medium')
    
    if not text_content:
        return jsonify({'error': 'Text content is required'}), 400
    
    try:
        gemini_client = GeminiClient()
        
        if not gemini_client.is_available():
            return jsonify({'error': 'AI features unavailable'}), 503
        
        length_instructions = {
            'short': 'Provide a very brief summary (1-2 sentences)',
            'medium': 'Provide a concise summary (3-5 sentences)',
            'detailed': 'Provide a comprehensive summary (5-7 sentences)'
        }
        
        prompt = f"""
        {length_instructions.get(summary_length, 'Provide a concise summary')}
        
        Text to summarize:
        {text_content}
        
        Focus on the key points and main ideas.
        """
        
        response = gemini_client.generate_content(prompt)
        
        if response:
            return jsonify({'summary': response})
        else:
            return jsonify({'error': 'Failed to generate summary'}), 500
            
    except Exception as e:
        current_app.logger.error(f"AI summarization error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@ai_tool_bp.route('/ai/improve-writing', methods=['POST'])
@login_required
def improve_writing():
    """Improve and enhance writing"""
    text_content = request.json.get('text_content')
    improvement_type = request.json.get('type', 'clarity')
    
    if not text_content:
        return jsonify({'error': 'Text content is required'}), 400
    
    try:
        gemini_client = GeminiClient()
        
        if not gemini_client.is_available():
            return jsonify({'error': 'AI features unavailable'}), 503
        
        improvement_instructions = {
            'clarity': 'Improve the clarity and readability',
            'conciseness': 'Make it more concise and to the point',
            'professional': 'Make it more professional and formal',
            'casual': 'Make it more casual and friendly',
            'persuasive': 'Make it more persuasive and compelling'
        }
        
        prompt = f"""
        {improvement_instructions.get(improvement_type, 'Improve the writing')}:
        
        Original text:
        {text_content}
        
        Please provide the improved version while maintaining the original meaning.
        """
        
        response = gemini_client.generate_content(prompt)
        
        if response:
            return jsonify({'improved_text': response})
        else:
            return jsonify({'error': 'Failed to improve text'}), 500
            
    except Exception as e:
        current_app.logger.error(f"AI writing improvement error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500
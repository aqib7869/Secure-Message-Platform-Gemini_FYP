# app/ai_writer.py
from flask import Blueprint, render_template, request, jsonify, flash, current_app
from flask_login import login_required, current_user
from app.gemini_client import GeminiClient

ai_writer_bp = Blueprint('ai_writer', __name__)

@ai_writer_bp.route('/ai/writer', methods=['GET', 'POST'])
@ai_writer_bp.route('/ai/write', methods=['GET', 'POST'])
@login_required
def ai_writer():
    """Main AI writing interface"""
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
                flash('AI features are currently unavailable. Please check your API configuration.', 'warning')
                return render_template('ai_write.html', 
                                    prompt=prompt,
                                    writing_style=writing_style,
                                    tone=tone,
                                    length=length)
            
            # Enhanced prompt engineering
            enhanced_prompt = f"""
            Write content with the following specifications:
            
            Original Prompt: {prompt}
            Writing Style: {writing_style}
            Tone: {tone}
            Length: {length}
            
            Please provide well-structured, engaging content that matches these requirements.
            Ensure the content is appropriate for a professional messaging platform.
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

@ai_writer_bp.route('/api/ai/improve', methods=['POST'])
@login_required
def improve_text():
    """Improve existing text using AI"""
    data = request.get_json()
    text = data.get('text')
    improvement_type = data.get('type', 'clarity')
    
    if not text:
        return jsonify({'error': 'Text is required'}), 400
    
    try:
        gemini_client = GeminiClient()
        
        if not gemini_client.is_available():
            return jsonify({'error': 'AI features unavailable'}), 503
        
        improvement_prompts = {
            'clarity': f"Improve the clarity and readability of this text while maintaining its original meaning:\n\n{text}",
            'conciseness': f"Make this text more concise and to the point:\n\n{text}",
            'professional': f"Rewrite this text to be more professional and formal:\n\n{text}",
            'casual': f"Make this text more casual and friendly:\n\n{text}",
            'persuasive': f"Make this text more persuasive and compelling:\n\n{text}"
        }
        
        prompt = improvement_prompts.get(improvement_type, improvement_prompts['clarity'])
        response = gemini_client.generate_content(prompt)
        
        if response:
            return jsonify({'improved_text': response})
        else:
            return jsonify({'error': 'Failed to improve text'}), 500
            
    except Exception as e:
        current_app.logger.error(f"AI text improvement error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@ai_writer_bp.route('/api/ai/summarize', methods=['POST'])
@login_required
def summarize():
    """Summarize long text content"""
    data = request.get_json()
    text = data.get('text')
    summary_length = data.get('length', 'medium')
    
    if not text:
        return jsonify({'error': 'Text is required'}), 400
    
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
        {text}
        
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

@ai_writer_bp.route('/api/ai/grammar', methods=['POST'])
@login_required
def check_grammar():
    """Check and correct grammar"""
    data = request.get_json()
    text = data.get('text')
    
    if not text:
        return jsonify({'error': 'Text is required'}), 400
    
    try:
        gemini_client = GeminiClient()
        
        if not gemini_client.is_available():
            return jsonify({'error': 'AI features unavailable'}), 503
        
        prompt = f"""
        Check the following text for grammar, spelling, and punctuation errors. 
        Provide the corrected version and briefly explain the main changes:
        
        Text: {text}
        """
        
        response = gemini_client.generate_content(prompt)
        
        if response:
            # Parse response to separate corrected text and explanations
            lines = response.split('\n')
            corrected_text = lines[0] if lines else text
            explanation = '\n'.join(lines[1:]) if len(lines) > 1 else 'No major errors found.'
            
            return jsonify({
                'corrected_text': corrected_text,
                'explanation': explanation
            })
        else:
            return jsonify({'error': 'Failed to check grammar'}), 500
            
    except Exception as e:
        current_app.logger.error(f"AI grammar check error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@ai_writer_bp.route('/api/ai/tone-analysis', methods=['POST'])
@login_required
def analyze_tone():
    """Analyze the tone of text"""
    data = request.get_json()
    text = data.get('text')
    
    if not text:
        return jsonify({'error': 'Text is required'}), 400
    
    try:
        gemini_client = GeminiClient()
        
        if not gemini_client.is_available():
            return jsonify({'error': 'AI features unavailable'}), 503
        
        prompt = f"""
        Analyze the tone of the following text and provide insights about:
        1. Overall tone (formal, casual, friendly, professional, etc.)
        2. Emotional undertones
        3. Suggestions for tone adjustment if needed
        
        Text: {text}
        
        Please provide the analysis in a structured format.
        """
        
        response = gemini_client.generate_content(prompt)
        
        if response:
            return jsonify({'tone_analysis': response})
        else:
            return jsonify({'error': 'Failed to analyze tone'}), 500
            
    except Exception as e:
        current_app.logger.error(f"AI tone analysis error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@ai_writer_bp.route('/api/ai/suggest-replies', methods=['POST'])
@login_required
def suggest_replies():
    """Generate suggested replies for a message"""
    data = request.get_json()
    message = data.get('message')
    reply_style = data.get('style', 'professional')
    num_suggestions = data.get('num_suggestions', 3)
    
    if not message:
        return jsonify({'error': 'Message is required'}), 400
    
    try:
        gemini_client = GeminiClient()
        
        if not gemini_client.is_available():
            return jsonify({'error': 'AI features unavailable'}), 503
        
        prompt = f"""
        Based on the following message, generate {num_suggestions} suggested replies in a {reply_style} tone:
        
        Message: {message}
        
        Provide the replies as a numbered list with varied approaches (acknowledging, asking questions, providing solutions, etc.).
        """
        
        response = gemini_client.generate_content(prompt)
        
        if response:
            # Parse the response to extract individual suggestions
            suggestions = []
            lines = response.split('\n')
            
            for line in lines:
                line = line.strip()
                # Remove numbering and clean up the text
                if line and any(line.startswith(str(i)) for i in range(1, num_suggestions + 1)):
                    # Remove the number and any following punctuation
                    clean_line = line.split('.', 1)[1].strip() if '.' in line else line
                    suggestions.append(clean_line)
            
            return jsonify({'suggestions': suggestions[:num_suggestions]})
        else:
            return jsonify({'error': 'Failed to generate suggestions'}), 500
            
    except Exception as e:
        current_app.logger.error(f"AI reply suggestion error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500
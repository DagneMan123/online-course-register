"""
Professional AI Quiz Generator - Direct API Approach
Uses direct HTTP requests to Gemini API (bypasses deprecated SDK)
"""

import json
import logging
import requests
import re
from typing import List, Dict, Optional, Tuple
from django.conf import settings

logger = logging.getLogger(__name__)


def calculate_question_count(description: str) -> int:
    """
    Calculate number of questions based on description length.
    
    Args:
        description: Lesson description text
    
    Returns:
        Number of questions to generate (1, 3, or 5)
    """
    length = len(description.strip())
    
    if length < 100:
        return 1
    elif length <= 300:
        return 3
    else:
        return 5


def generate_quiz_from_lesson(lesson, num_questions: int = None) -> Tuple[Optional[List[Dict]], str]:
    """
    Generate quiz questions from lesson using direct API calls.
    Dynamically determines question count based on description length.
    
    Args:
        lesson: Lesson object
        num_questions: Number of questions (optional, auto-calculated if None)
    
    Returns:
        Tuple of (questions_data, status_message)
    """
    
    try:
        # Validate lesson description
        if not lesson.description or len(lesson.description.strip()) < 50:
            return None, "Please write a more detailed description (at least 50 characters) to generate a quiz."
        
        content = lesson.description.strip()
        
        # Calculate dynamic question count if not provided
        if num_questions is None:
            num_questions = calculate_question_count(content)
        
        logger.info(f"Using lesson description: {len(content)} characters")
        logger.info(f"Generating {num_questions} questions based on content length")
        
        # Generate quiz with direct API
        questions_data = generate_quiz_direct_api(content, num_questions)
        
        if questions_data:
            logger.info(f"Successfully generated {len(questions_data)} questions")
            return questions_data, f"Successfully generated {len(questions_data)} questions"
        
        return None, "Failed to generate quiz. Please try again or create questions manually."
    
    except Exception as e:
        logger.error(f"Error in generate_quiz_from_lesson: {str(e)}", exc_info=True)
        # Return actual error message to user
        return None, f"API Error: {str(e)}"


def generate_quiz_direct_api(content: str, num_questions: int = 5) -> Optional[List[Dict]]:
    """
    Generate quiz using Google Generative AI SDK.
    Uses ONLY gemini-2.5-flash - no loops, no fallbacks.
    """
    
    api_key = getattr(settings, 'GEMINI_API_KEY', None)
    if not api_key or api_key.strip() == '':
        error_msg = "GEMINI_API_KEY not configured in settings"
        logger.error(error_msg)
        print(f'Gemini Error: {error_msg}')
        raise ValueError(error_msg)
    
    try:
        # Import Google Generative AI SDK
        import google.generativeai as genai
        
        # Configure API key
        genai.configure(api_key=api_key)
        
        # Use ONLY gemini-flash-latest - most stable free model
        # No fallbacks, no retries - just one request
        model_name = 'gemini-flash-latest'
        model = genai.GenerativeModel(model_name)
        
        print(f'Using model: {model_name}')
        print(f'Making request for {num_questions} questions')
        
        # Build prompt with dynamic question count
        prompt = f"""You are a Senior Technical Instructor creating a quiz assessment.

LESSON CONTENT:
{content}

TASK: Create {num_questions} Multiple Choice Questions (MCQs) based ONLY on the specific concepts mentioned in the lesson content above.

CRITICAL REQUIREMENTS:
1. Each question MUST be about a SPECIFIC concept from the lesson text
2. Questions must be DIFFERENT from each other
3. Each question object MUST have its own "options" array with exactly 4 items
4. Each option MUST have "text" and "is_correct" fields
5. Exactly ONE option per question must have "is_correct": true
6. Use CONCRETE technical terms from the lesson
7. Avoid generic phrases like "A system for managing resources"
8. Make incorrect choices plausible but clearly wrong

OUTPUT FORMAT: Return ONLY a raw JSON array (NO markdown, NO code blocks, NO backticks):
[
  {{
    "question": "What is the primary purpose of X in the lesson?",
    "options": [
      {{"text": "Specific answer A", "is_correct": true}},
      {{"text": "Specific answer B", "is_correct": false}},
      {{"text": "Specific answer C", "is_correct": false}},
      {{"text": "Specific answer D", "is_correct": false}}
    ],
    "explanation": "Brief explanation why A is correct"
  }}
]

CRITICAL: Return ONLY the JSON array. NO other text. NO markdown. NO backticks."""
        
        # Make SINGLE request - no retries, no fallbacks
        response = model.generate_content(prompt)
        
        # Extract text from response
        if not response or not response.text:
            error_msg = "Empty response from Gemini API"
            print(f'Gemini Error: {error_msg}')
            raise Exception(error_msg)
        
        text = response.text.strip()
        print(f'Received response: {len(text)} characters')
        
        # Clean markdown backticks before parsing
        text = clean_json_response(text)
        
        # Parse JSON
        try:
            questions_data = json.loads(text)
        except json.JSONDecodeError as e:
            print(f'Gemini Error: JSON parse failed - {e}')
            print(f'Response text: {text[:500]}')
            raise Exception(f"Failed to parse JSON response: {e}")
        
        if not isinstance(questions_data, list) or len(questions_data) == 0:
            error_msg = "Invalid response format - expected JSON array of questions"
            print(f'Gemini Error: {error_msg}')
            raise Exception(error_msg)
        
        # Validate questions
        validated = []
        for i, q in enumerate(questions_data):
            if validate_question_new_format(q, i + 1):
                validated.append(q)
        
        if not validated:
            error_msg = "No valid questions after validation"
            print(f'Gemini Error: {error_msg}')
            raise Exception(error_msg)
        
        print(f'✅ Successfully generated {len(validated)} questions using {model_name}')
        logger.info(f"✅ Successfully generated {len(validated)} questions using {model_name}")
        return validated
        
    except ImportError as e:
        error_msg = f"google-generativeai package not installed: {e}"
        print(f'Gemini Error: {error_msg}')
        logger.error(error_msg)
        raise Exception("Please install: pip install google-generativeai")
    except Exception as e:
        error_msg = str(e)
        print(f'Gemini Error: {error_msg}')
        logger.error(f"Quiz generation failed: {error_msg}", exc_info=True)
        raise


def clean_json_response(text: str) -> str:
    """
    Aggressively clean JSON response from AI to remove markdown formatting.
    
    Args:
        text: Raw response text from AI
    
    Returns:
        Cleaned JSON text
    """
    
    # Remove markdown code blocks with backticks
    # Pattern: ```json ... ``` or ``` ... ```
    text = re.sub(r'^```(?:json)?\s*\n', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n```\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^```(?:json)?', '', text)
    text = re.sub(r'```$', '', text)
    
    # Remove any remaining backticks
    text = text.replace('```', '')
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def validate_question_new_format(q: Dict, num: int) -> bool:
    """
    Validate question in new format with embedded options array.
    
    Args:
        q: Question dictionary with options array
        num: Question number for logging
    
    Returns:
        True if valid, False otherwise
    """
    
    if not isinstance(q, dict):
        logger.warning(f"Question {num} is not a dictionary")
        return False
    
    # Check required fields
    if 'question' not in q or 'options' not in q:
        logger.warning(f"Question {num} missing required fields (question or options)")
        return False
    
    # Validate question text
    question_text = str(q['question']).strip()
    if len(question_text) < 10:
        logger.warning(f"Question {num} text too short")
        return False
    
    # Validate options array
    options = q['options']
    if not isinstance(options, list) or len(options) != 4:
        logger.warning(f"Question {num} must have exactly 4 options, got {len(options) if isinstance(options, list) else 'not a list'}")
        return False
    
    # Validate each option
    correct_count = 0
    option_texts = []
    
    for i, opt in enumerate(options):
        if not isinstance(opt, dict):
            logger.warning(f"Question {num} option {i+1} is not a dictionary")
            return False
        
        if 'text' not in opt or 'is_correct' not in opt:
            logger.warning(f"Question {num} option {i+1} missing text or is_correct field")
            return False
        
        opt_text = str(opt['text']).strip()
        
        if len(opt_text) < 2:
            logger.warning(f"Question {num} option {i+1} text too short")
            return False
        
        if len(opt_text) > 200:
            logger.warning(f"Question {num} option {i+1} text too long")
            return False
        
        option_texts.append(opt_text)
        
        if opt['is_correct']:
            correct_count += 1
    
    # Check for duplicate options
    if len(option_texts) != len(set(option_texts)):
        logger.warning(f"Question {num} has duplicate options")
        return False
    
    # Must have exactly one correct answer
    if correct_count != 1:
        logger.warning(f"Question {num} has {correct_count} correct answers, expected 1")
        return False
    
    # Detect generic garbage phrases
    generic_phrases = [
        'a system for managing resources',
        'a method for optimizing performance',
        'a framework for implementing best practices',
        'a tool for testing',
        'a framework for development',
        'a system for managing',
        'a method for optimization'
    ]
    
    for i, opt_text in enumerate(option_texts):
        opt_lower = opt_text.lower()
        for generic in generic_phrases:
            if generic in opt_lower:
                logger.warning(f"Question {num} option {i+1} contains generic phrase: {generic}")
                return False
    
    return True


def validate_question(q: Dict, num: int) -> bool:
    """
    Validate question format and detect generic/garbage content.
    
    Args:
        q: Question dictionary
        num: Question number for logging
    
    Returns:
        True if valid, False otherwise
    """
    
    if not isinstance(q, dict):
        logger.warning(f"Question {num} is not a dictionary")
        return False
    
    # Check required fields
    if 'question' not in q or 'choices' not in q or 'correct_answer' not in q:
        logger.warning(f"Question {num} missing required fields")
        return False
    
    # Validate question text
    question_text = str(q['question']).strip()
    if len(question_text) < 10:
        logger.warning(f"Question {num} text too short")
        return False
    
    # Validate choices
    choices = q['choices']
    if not isinstance(choices, list) or len(choices) != 4:
        logger.warning(f"Question {num} must have exactly 4 choices, got {len(choices)}")
        return False
    
    # Convert choices to strings for comparison
    choices_str = [str(choice).strip() for choice in choices]
    
    # Check for duplicate choices
    if len(choices_str) != len(set(choices_str)):
        logger.warning(f"Question {num} has duplicate choices")
        return False
    
    # Validate each choice
    for i, choice in enumerate(choices_str):
        if len(choice) < 2:
            logger.warning(f"Question {num} choice {i+1} too short")
            return False
        if len(choice) > 200:
            logger.warning(f"Question {num} choice {i+1} too long")
            return False
    
    # Validate correct_answer is in choices
    correct_answer = str(q['correct_answer']).strip()
    if correct_answer not in choices_str:
        logger.warning(f"Question {num} correct answer '{correct_answer}' not in choices")
        return False
    
    # Detect generic garbage phrases
    generic_phrases = [
        'a system for managing resources',
        'a method for optimizing performance',
        'a framework for implementing best practices',
        'a tool for testing',
        'a framework for development',
        'a system for managing',
        'a method for optimization'
    ]
    
    for i, choice in enumerate(choices_str):
        choice_lower = choice.lower()
        for generic in generic_phrases:
            if generic in choice_lower:
                logger.warning(f"Question {num} choice {i+1} contains generic phrase: {generic}")
                return False
    
    return True


def convert_to_db_format(q: Dict) -> Optional[Dict]:
    """
    Convert AI response format to database format.
    Now supports new format where options are already embedded in the question.
    
    Old format: {"question": "...", "choices": ["A", "B", "C", "D"], "correct_answer": "A"}
    New format: {"question": "...", "options": [{"text": "A", "is_correct": true}, ...]}
    DB format: {"question": "...", "options": [{"text": "A", "is_correct": true}, ...]}
    
    Args:
        q: Question in AI format
    
    Returns:
        Question in database format or None if conversion fails
    """
    
    try:
        question_text = str(q['question']).strip()
        explanation = str(q.get('explanation', '')).strip()
        
        # Check if new format (with options array)
        if 'options' in q:
            # New format - options already in correct structure
            options = q['options']
            
            # Verify exactly one correct answer
            correct_count = sum(1 for opt in options if opt.get('is_correct', False))
            if correct_count != 1:
                logger.warning(f"Question has {correct_count} correct answers, expected 1")
                return None
            
            return {
                'question': question_text,
                'options': options,
                'explanation': explanation
            }
        
        # Old format - convert from choices/correct_answer
        elif 'choices' in q and 'correct_answer' in q:
            choices = q['choices']
            correct_answer = str(q['correct_answer']).strip()
            
            # Convert choices to options format
            options = []
            for choice in choices:
                choice_text = str(choice).strip()
                is_correct = (choice_text == correct_answer)
                
                options.append({
                    'text': choice_text,
                    'is_correct': is_correct
                })
            
            # Verify exactly one correct answer
            correct_count = sum(1 for opt in options if opt['is_correct'])
            if correct_count != 1:
                logger.warning(f"Question has {correct_count} correct answers, expected 1")
                return None
            
            return {
                'question': question_text,
                'options': options,
                'explanation': explanation
            }
        
        else:
            logger.error("Question missing both 'options' and 'choices' fields")
            return None
        
    except Exception as e:
        logger.error(f"Conversion error: {e}")
        return None


def generate_quiz_from_lessons(lessons, num_questions: int = 8) -> Tuple[Optional[List[Dict]], str]:
    """
    Generate quiz from multiple lessons (legacy function - redirects to single lesson).
    
    Args:
        lessons: List of lesson objects
        num_questions: Number of questions to generate
    
    Returns:
        Tuple of (questions_data, status_message)
    """
    
    if not lessons or len(lessons) == 0:
        return None, "No lessons provided"
    
    # Use first lesson with substantial content
    for lesson in lessons:
        if lesson.description and len(lesson.description.strip()) >= 50:
            return generate_quiz_from_lesson(lesson, num_questions)
    
    return None, "Please add more detailed lesson descriptions to generate a quiz."
"""
AI Service Integration for EduFlow
Handles connections to Google Gemini API
Generates quiz questions from lesson content
"""

import os
import json
import logging
import re
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """Base exception for AI service errors"""
    pass


class APIConnectionError(AIServiceError):
    """Raised when API connection fails"""
    pass


class APIAuthenticationError(AIServiceError):
    """Raised when API authentication fails"""
    pass


class APIRateLimitError(AIServiceError):
    """Raised when API rate limit is exceeded"""
    pass


class InvalidResponseError(AIServiceError):
    """Raised when API returns invalid response"""
    pass


class GeminiService:
    """Google Gemini API service for question generation"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Gemini service
        
        Args:
            api_key: Google Gemini API key (if None, will try to get from env)
        """
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        # OPTIMIZATION: Use gemini-1.5-flash for 5x faster responses
        self.model = "gemini-1.5-flash"
        self.max_retries = 3
        self.timeout = 30
        
        if not self.api_key:
            logger.warning("GEMINI_API_KEY not found in environment variables")
    
    def generate_questions(self, lesson_content: str, num_questions: int = 5) -> List[Dict[str, Any]]:
        """
        Generate multiple-choice questions from lesson content using Google Gemini API
        
        Args:
            lesson_content: The lesson text to generate questions from
            num_questions: Number of questions to generate (default: 5)
        
        Returns:
            List of question dictionaries with format:
            {
                'question': 'Question text',
                'choices': ['A', 'B', 'C', 'D'],
                'correct_answer': 'A',
                'explanation': 'Why this answer is correct'
            }
        
        Raises:
            APIConnectionError: If connection to API fails
            APIAuthenticationError: If API key is invalid
            APIRateLimitError: If rate limit is exceeded
            InvalidResponseError: If response format is invalid
        """
        try:
            import google.generativeai as genai
        except ImportError:
            raise APIConnectionError(
                "Google Generative AI library not installed. Install with: pip install google-generativeai"
            )
        
        if not self.api_key:
            raise APIAuthenticationError(
                "GEMINI_API_KEY not configured. Set it in your .env file or environment variables."
            )
        
        # Configure Gemini API
        genai.configure(api_key=self.api_key)
        
        # Truncate content to avoid token limits
        content = self._truncate_content(lesson_content)
        
        # Prepare prompt
        prompt = self._prepare_prompt(content, num_questions)
        
        try:
            # Initialize the model
            model = genai.GenerativeModel(self.model)
            
            # OPTIMIZATION: Use faster settings for gemini-1.5-flash
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,  # Lower for faster, more focused responses
                    max_output_tokens=1500,  # Reduced for faster generation
                    top_p=0.8,  # Faster sampling
                )
            )
            
            # Extract response text
            response_text = response.text.strip()
            
            # Parse JSON
            questions = json.loads(response_text)
            
            # Validate response
            if not self._validate_response(questions):
                raise InvalidResponseError("Response format is invalid")
            
            # Ensure exactly num_questions
            return questions[:num_questions]
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {e}")
            raise InvalidResponseError(f"Failed to parse response: {str(e)}")
        
        except Exception as e:
            error_str = str(e).lower()
            
            if 'authentication' in error_str or 'api_key' in error_str:
                logger.error(f"Gemini authentication failed: {e}")
                raise APIAuthenticationError(f"Gemini authentication failed: {str(e)}")
            
            elif 'rate' in error_str or 'quota' in error_str:
                logger.error(f"Gemini rate limit exceeded: {e}")
                raise APIRateLimitError(f"Gemini rate limit exceeded: {str(e)}")
            
            else:
                logger.error(f"Gemini API error: {e}")
                raise APIConnectionError(f"Gemini API error: {str(e)}")
    
    def _prepare_prompt(self, content: str, num_questions: int) -> str:
        """Prepare the Technical Exam Creator prompt for Gemini"""
        return f"""Role: Technical Exam Creator

Task: Forget about PDFs or documents. Use ONLY the following short text to create {num_questions} Multiple Choice Questions.

TEXT:
{content}

CRITICAL RULES FOR TECHNICAL QUESTIONS:
1. Focus ONLY on Technical Nouns (e.g., V8 Engine, NPM, Asynchronous, API, Framework, Database, Algorithm)
2. NEVER use filler words as question subjects: "Additionally", "Which", "Unlike", "However", "Moreover", "Furthermore"
3. Question subjects must be CONCRETE technical terms from the text
4. Do NOT reference documents, PDFs, or "According to the document"
5. Ensure the "correct_answer" is one of the items in the "choices" list
6. The 3 wrong choices must be related to the topic but incorrect
7. Use ONLY the provided text - do not add external knowledge

GOOD Question Examples:
- "What is Node.js primarily used for?"
- "How does the V8 Engine process JavaScript?"
- "What does NPM stand for?"

BAD Question Examples (AVOID):
- "Which of the following is true about Node.js?" (starts with filler word)
- "Additionally, what feature does React provide?" (starts with filler word)
- "Unlike other frameworks, what makes Vue special?" (starts with filler word)

Format: Respond with a JSON array only:
[{{"question": "What is [TECHNICAL_NOUN]?", "choices": ["A", "B", "C", "D"], "correct_answer": "...", "explanation": "..."}}]

Return ONLY the JSON array, no other text."""
    
    def _truncate_content(self, content: str, max_chars: int = 2000) -> str:
        """
        Truncate content to avoid token limits and filter out junk text
        
        Args:
            content: Content to truncate and filter
            max_chars: Maximum characters (default: 2000)
        
        Returns:
            Filtered and truncated content
        """
        # Filter out copyright, trademark, and legal text
        filtered_lines = []
        junk_patterns = [
            r"(?i)(copyright|©|trademark|™|®|all rights reserved)",
            r"(?i)(o'reilly|oreilly)",
            r"(?i)(free ebook|free pdf|download)",
            r"(?i)(page \d+|chapter \d+|section \d+)",
            r"(?i)(author|editor|publisher|isbn)",
            r"(?i)(table of contents|index|glossary|appendix)",
            r"(?i)(www\.|http|ftp|\.com|\.org)",
            r"(?i)(confidential|proprietary|legal notice)",
            r"(?i)(trademarks|registered trademark)",
        ]
        
        for line in content.split('\n'):
            # Skip lines that match junk patterns
            skip_line = False
            for pattern in junk_patterns:
                if re.search(pattern, line):
                    skip_line = True
                    break
            
            if not skip_line and line.strip():
                filtered_lines.append(line)
        
        filtered_content = '\n'.join(filtered_lines)
        
        # Truncate to max length
        if len(filtered_content) > max_chars:
            return filtered_content[:max_chars] + "..."
        return filtered_content
    
    def _validate_response(self, questions: List[Dict]) -> bool:
        """
        Validate that response has correct format and meets strict quality requirements.
        
        New format:
        {
            "question": "...",
            "choices": ["A", "B", "C", "D"],
            "correct_answer": "...",
            "explanation": "..."
        }
        
        Args:
            questions: List of question dictionaries
        
        Returns:
            True if valid, False otherwise
        """
        if not isinstance(questions, list):
            logger.warning("Response is not a list")
            return False
        
        if len(questions) == 0:
            logger.warning("Response contains no questions")
            return False
        
        for idx, q in enumerate(questions):
            if not isinstance(q, dict):
                logger.warning(f"Question {idx} is not a dictionary")
                return False
            
            # Check required fields
            if 'question' not in q or 'choices' not in q or 'correct_answer' not in q:
                logger.warning(f"Question {idx} missing required fields")
                return False
            
            question_text = str(q.get('question', '')).strip()
            if not question_text or len(question_text) < 10:
                logger.warning(f"Question {idx} text is too short: {question_text}")
                return False
            
            # Check choices format
            if not isinstance(q['choices'], list):
                logger.warning(f"Question {idx} choices is not a list")
                return False
            
            if len(q['choices']) != 4:
                logger.warning(f"Question {idx} has {len(q['choices'])} choices, expected 4")
                return False
            
            # Check correct_answer is in choices
            correct_answer = str(q.get('correct_answer', '')).strip()
            if correct_answer not in q['choices']:
                logger.warning(f"Question {idx} correct_answer '{correct_answer}' not in choices")
                return False
            
            # Validate each choice
            for choice_idx, choice in enumerate(q['choices']):
                choice_text = str(choice).strip()
                
                if not choice_text or len(choice_text) < 2:
                    logger.warning(f"Question {idx} choice {choice_idx} is too short")
                    return False
                
                if len(choice_text) > 200:
                    logger.warning(f"Question {idx} choice {choice_idx} is too long")
                    return False
        
        return True


def generate_quiz_questions(
    lesson_content: str,
    num_questions: int = 5,
    api_key: Optional[str] = None
) -> Dict[str, Any]:
    """
    Generate quiz questions from lesson content using Google Gemini
    
    This is the main entry point for question generation.
    
    Args:
        lesson_content: The lesson text to generate questions from
        num_questions: Number of questions to generate (default: 5)
        api_key: Optional API key (if None, will try to get from env)
    
    Returns:
        Dictionary with format:
        {
            'success': True/False,
            'questions': [...],  # List of question dicts if success
            'error': 'Error message if failed',
            'count': Number of questions generated
        }
    
    Example:
        >>> result = generate_quiz_questions("Lesson content here...")
        >>> if result['success']:
        ...     for q in result['questions']:
        ...         print(q['question'])
        ... else:
        ...     print(f"Error: {result['error']}")
    """
    
    # Validate input
    if not lesson_content or not lesson_content.strip():
        return {
            'success': False,
            'questions': [],
            'error': 'Lesson content cannot be empty',
            'count': 0
        }
    
    if num_questions < 1 or num_questions > 20:
        return {
            'success': False,
            'questions': [],
            'error': 'Number of questions must be between 1 and 20',
            'count': 0
        }
    
    try:
        # Create service
        service = GeminiService(api_key)
        
        # Generate questions
        questions = service.generate_questions(lesson_content, num_questions)
        
        return {
            'success': True,
            'questions': questions,
            'error': None,
            'count': len(questions)
        }
    
    except APIAuthenticationError as e:
        logger.error(f"Authentication error: {e}")
        return {
            'success': False,
            'questions': [],
            'error': f'Authentication failed: {str(e)}',
            'count': 0
        }
    
    except APIRateLimitError as e:
        logger.error(f"Rate limit error: {e}")
        return {
            'success': False,
            'questions': [],
            'error': f'Rate limit exceeded. Please try again later.',
            'count': 0
        }
    
    except APIConnectionError as e:
        logger.error(f"Connection error: {e}")
        return {
            'success': False,
            'questions': [],
            'error': f'Connection failed: {str(e)}',
            'count': 0
        }
    
    except InvalidResponseError as e:
        logger.error(f"Invalid response: {e}")
        return {
            'success': False,
            'questions': [],
            'error': f'Invalid response from AI service: {str(e)}',
            'count': 0
        }
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return {
            'success': False,
            'questions': [],
            'error': f'Unexpected error: {str(e)}',
            'count': 0
        }

"""
PDF text extraction utility for AI quiz generation
Supports multiple PDF libraries with fallback options
"""

import logging
from typing import Tuple, Optional, Dict

logger = logging.getLogger(__name__)


def check_pdf_libraries() -> Dict[str, bool]:
    """
    Check which PDF extraction libraries are available.
    
    Returns:
        Dictionary with library availability status
    """
    libraries = {
        'pypdf2': False,
        'pdfplumber': False,
        'pymupdf': False,
        'any_available': False
    }
    
    try:
        import PyPDF2
        libraries['pypdf2'] = True
        logger.info("PyPDF2 library available")
    except ImportError:
        logger.debug("PyPDF2 not available")
    
    try:
        import pdfplumber
        libraries['pdfplumber'] = True
        logger.info("pdfplumber library available")
    except ImportError:
        logger.debug("pdfplumber not available")
    
    try:
        import fitz  # PyMuPDF
        libraries['pymupdf'] = True
        logger.info("PyMuPDF library available")
    except ImportError:
        logger.debug("PyMuPDF not available")
    
    libraries['any_available'] = any([libraries['pypdf2'], libraries['pdfplumber'], libraries['pymupdf']])
    
    return libraries


def extract_text_with_pypdf2(pdf_path: str) -> Tuple[Optional[str], str]:
    """
    Extract text from PDF using PyPDF2.
    
    Args:
        pdf_path: Path to the PDF file
    
    Returns:
        Tuple of (extracted_text, status_message)
    """
    try:
        import PyPDF2
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            if len(pdf_reader.pages) == 0:
                return None, "PDF file has no pages"
            
            text_content = []
            
            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text and page_text.strip():
                        text_content.append(page_text.strip())
                        logger.debug(f"Extracted text from page {page_num + 1}: {len(page_text)} characters")
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
                    continue
            
            if not text_content:
                return None, "No readable text found in PDF (may contain only images)"
            
            full_text = '\n\n'.join(text_content)
            
            # Clean up the text
            full_text = clean_extracted_text(full_text)
            
            if len(full_text.strip()) < 50:
                return None, "Extracted text too short (less than 50 characters)"
            
            logger.info(f"Successfully extracted {len(full_text)} characters from {len(pdf_reader.pages)} pages using PyPDF2")
            return full_text, f"Successfully extracted text using PyPDF2 ({len(pdf_reader.pages)} pages)"
            
    except ImportError:
        return None, "PyPDF2 library not installed"
    except FileNotFoundError:
        return None, "PDF file not found"
    except Exception as e:
        logger.error(f"PyPDF2 extraction failed: {e}")
        return None, f"PyPDF2 extraction failed: {str(e)}"


def extract_text_with_pdfplumber(pdf_path: str) -> Tuple[Optional[str], str]:
    """
    Extract text from PDF using pdfplumber (more accurate for complex layouts).
    
    Args:
        pdf_path: Path to the PDF file
    
    Returns:
        Tuple of (extracted_text, status_message)
    """
    try:
        import pdfplumber
        
        text_content = []
        
        with pdfplumber.open(pdf_path) as pdf:
            if len(pdf.pages) == 0:
                return None, "PDF file has no pages"
            
            for page_num, page in enumerate(pdf.pages):
                try:
                    page_text = page.extract_text()
                    if page_text and page_text.strip():
                        text_content.append(page_text.strip())
                        logger.debug(f"Extracted text from page {page_num + 1}: {len(page_text)} characters")
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
                    continue
            
            if not text_content:
                return None, "No readable text found in PDF (may contain only images)"
            
            full_text = '\n\n'.join(text_content)
            
            # Clean up the text
            full_text = clean_extracted_text(full_text)
            
            if len(full_text.strip()) < 50:
                return None, "Extracted text too short (less than 50 characters)"
            
            logger.info(f"Successfully extracted {len(full_text)} characters from {len(pdf.pages)} pages using pdfplumber")
            return full_text, f"Successfully extracted text using pdfplumber ({len(pdf.pages)} pages)"
            
    except ImportError:
        return None, "pdfplumber library not installed"
    except FileNotFoundError:
        return None, "PDF file not found"
    except Exception as e:
        logger.error(f"pdfplumber extraction failed: {e}")
        return None, f"pdfplumber extraction failed: {str(e)}"


def extract_text_with_pymupdf(pdf_path: str) -> Tuple[Optional[str], str]:
    """
    Extract text from PDF using PyMuPDF (fastest option).
    
    Args:
        pdf_path: Path to the PDF file
    
    Returns:
        Tuple of (extracted_text, status_message)
    """
    try:
        import fitz  # PyMuPDF
        
        text_content = []
        
        pdf_document = fitz.open(pdf_path)
        
        if pdf_document.page_count == 0:
            pdf_document.close()
            return None, "PDF file has no pages"
        
        for page_num in range(pdf_document.page_count):
            try:
                page = pdf_document[page_num]
                page_text = page.get_text()
                if page_text and page_text.strip():
                    text_content.append(page_text.strip())
                    logger.debug(f"Extracted text from page {page_num + 1}: {len(page_text)} characters")
            except Exception as e:
                logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
                continue
        
        pdf_document.close()
        
        if not text_content:
            return None, "No readable text found in PDF (may contain only images)"
        
        full_text = '\n\n'.join(text_content)
        
        # Clean up the text
        full_text = clean_extracted_text(full_text)
        
        if len(full_text.strip()) < 50:
            return None, "Extracted text too short (less than 50 characters)"
        
        logger.info(f"Successfully extracted {len(full_text)} characters from {pdf_document.page_count} pages using PyMuPDF")
        return full_text, f"Successfully extracted text using PyMuPDF ({pdf_document.page_count} pages)"
        
    except ImportError:
        return None, "PyMuPDF library not installed"
    except FileNotFoundError:
        return None, "PDF file not found"
    except Exception as e:
        logger.error(f"PyMuPDF extraction failed: {e}")
        return None, f"PyMuPDF extraction failed: {str(e)}"


def clean_extracted_text(text: str) -> str:
    """
    Clean and normalize extracted PDF text.
    Removes headers, footers, and common junk text.
    
    Args:
        text: Raw extracted text
    
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    import re
    
    # Remove excessive whitespace
    text = re.sub(r' +', ' ', text)
    text = re.sub(r'\n+', '\n\n', text)
    
    # Remove common PDF artifacts and control characters
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\xff]', '', text)
    
    # Remove common PDF headers and footers
    # Remove page numbers (e.g., "- 1 -", "Page 1", "1")
    text = re.sub(r'^\s*[-–—]?\s*\d+\s*[-–—]?\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*Page\s+\d+\s*$', '', text, flags=re.IGNORECASE | re.MULTILINE)
    
    # Remove common footer text
    footer_patterns = [
        r'GoalKicker',
        r'Trademarks',
        r'©\s*\d{4}',  # Copyright notices
        r'All rights reserved',
        r'www\.\S+',  # URLs
        r'http[s]?://\S+',  # Full URLs
        r'^\s*\*\*\*\s*$',  # Separator lines
        r'^\s*---+\s*$',  # Dashes
        r'^\s*===+\s*$',  # Equals
        r'^\s*\.\.\.\s*$',  # Dots
        r'^\s*\|\s*$',  # Pipes
        r'^\s*\+\s*$',  # Plus signs
        r'^\s*#\s*$',  # Hash signs
        r'^\s*\*\s*$',  # Asterisks
        r'^\s*~\s*$',  # Tildes
        r'^\s*_+\s*$',  # Underscores
        r'^\s*\[\s*\]\s*$',  # Empty brackets
        r'^\s*\{\s*\}\s*$',  # Empty braces
        r'^\s*\(\s*\)\s*$',  # Empty parentheses
        r'^\s*<\s*>\s*$',  # Empty angle brackets
        r'^\s*\d+\s*$',  # Standalone numbers
        r'^\s*[a-z]\s*$',  # Single letters
        r'^\s*[A-Z]\s*$',  # Single uppercase letters
    ]
    
    for pattern in footer_patterns:
        text = re.sub(pattern, '', text, flags=re.MULTILINE)
    
    # Remove lines that are only special characters or very short
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        # Keep lines that have actual content (not just special chars or too short)
        if stripped and len(stripped) > 2 and not re.match(r'^[^\w\s]{1,3}$', stripped):
            cleaned_lines.append(line)
    
    text = '\n'.join(cleaned_lines)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    # Remove excessive blank lines
    text = re.sub(r'\n\n\n+', '\n\n', text)
    
    return text


def extract_text_from_pdf(pdf_path: str) -> Tuple[Optional[str], str]:
    """
    Extract text from PDF using the best available library.
    Tries multiple libraries in order of preference: pdfplumber > PyMuPDF > PyPDF2
    
    Args:
        pdf_path: Path to the PDF file
    
    Returns:
        Tuple of (extracted_text, status_message)
    """
    libraries = check_pdf_libraries()
    
    if not libraries['any_available']:
        return None, "No PDF extraction libraries available. Please install PyPDF2, pdfplumber, or PyMuPDF."
    
    # Try libraries in order of preference (accuracy and reliability)
    extraction_methods = []
    
    if libraries['pdfplumber']:
        extraction_methods.append(('pdfplumber', extract_text_with_pdfplumber))
    
    if libraries['pymupdf']:
        extraction_methods.append(('PyMuPDF', extract_text_with_pymupdf))
    
    if libraries['pypdf2']:
        extraction_methods.append(('PyPDF2', extract_text_with_pypdf2))
    
    last_error = "No extraction methods available"
    
    for library_name, extraction_func in extraction_methods:
        logger.info(f"Attempting PDF extraction with {library_name}")
        
        text, status = extraction_func(pdf_path)
        
        if text and len(text.strip()) >= 50:
            logger.info(f"Successfully extracted text using {library_name}")
            return text, status
        else:
            logger.warning(f"{library_name} extraction failed or returned insufficient text: {status}")
            last_error = status
    
    logger.error(f"All PDF extraction methods failed. Last error: {last_error}")
    return None, f"All extraction methods failed. Last error: {last_error}"
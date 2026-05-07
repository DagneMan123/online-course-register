from django import template
from django.utils.safestring import mark_safe
import re

register = template.Library()

@register.filter
def highlight_search(text, search_term):
    """
    Highlight search terms in text with HTML markup
    """
    if not search_term or not text:
        return text
    
    # Escape HTML in the original text
    from django.utils.html import escape
    escaped_text = escape(str(text))
    escaped_search = escape(str(search_term))
    
    # Create case-insensitive regex pattern
    pattern = re.compile(re.escape(escaped_search), re.IGNORECASE)
    
    # Replace matches with highlighted version
    highlighted = pattern.sub(
        lambda m: f'<span class="search-highlight">{m.group()}</span>',
        escaped_text
    )
    
    return mark_safe(highlighted)
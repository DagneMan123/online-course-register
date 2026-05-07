from django import template

register = template.Library()


@register.filter
def chr_filter(value):
    """Convert integer to character (e.g., 65 -> 'A')"""
    try:
        return chr(int(value))
    except (ValueError, TypeError):
        return value


@register.filter
def add_and_chr(value, arg):
    """Add two numbers and convert result to character"""
    try:
        result = int(value) + int(arg)
        return chr(result)
    except (ValueError, TypeError):
        return value

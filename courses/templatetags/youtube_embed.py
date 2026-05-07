"""
Template filters for YouTube and Vimeo embed URLs
"""
from django import template
import re

register = template.Library()


@register.filter(name='youtube_embed')
def youtube_embed(url):
    """
    Convert any YouTube URL to embed format.
    
    Usage in template:
        {{ lesson.video_url|youtube_embed }}
    
    Handles:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    - https://www.youtube.com/embed/VIDEO_ID
    - https://www.youtube-nocookie.com/embed/VIDEO_ID
    """
    if not url:
        return ''
    
    # YouTube URL patterns
    youtube_patterns = [
        r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})',
        r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/embed\/([a-zA-Z0-9_-]{11})',
        r'(?:https?:\/\/)?youtu\.be\/([a-zA-Z0-9_-]{11})',
        r'(?:https?:\/\/)?(?:www\.)?youtube-nocookie\.com\/embed\/([a-zA-Z0-9_-]{11})',
    ]
    
    # Try each pattern
    for pattern in youtube_patterns:
        match = re.search(pattern, url)
        if match:
            video_id = match.group(1)
            # Return privacy-enhanced embed URL
            return f"https://www.youtube-nocookie.com/embed/{video_id}"
    
    # If no match, return original URL
    return url


@register.filter(name='vimeo_embed')
def vimeo_embed(url):
    """
    Convert any Vimeo URL to embed format.
    
    Usage in template:
        {{ lesson.video_url|vimeo_embed }}
    
    Handles:
    - https://vimeo.com/VIDEO_ID
    - https://player.vimeo.com/video/VIDEO_ID
    """
    if not url:
        return ''
    
    # Vimeo URL pattern
    vimeo_pattern = r'(?:https?:\/\/)?(?:www\.)?vimeo\.com\/(\d+)'
    match = re.search(vimeo_pattern, url)
    
    if match:
        video_id = match.group(1)
        return f"https://player.vimeo.com/video/{video_id}"
    
    # If already embed URL, return as is
    if 'player.vimeo.com' in url:
        return url
    
    # If no match, return original URL
    return url


@register.filter(name='video_embed')
def video_embed(url):
    """
    Universal video embed filter - detects platform and returns embed URL.
    
    Usage in template:
        {{ lesson.video_url|video_embed }}
    
    Supports: YouTube, Vimeo
    """
    if not url:
        return ''
    
    # Check for YouTube
    if 'youtube.com' in url or 'youtu.be' in url or 'youtube-nocookie.com' in url:
        return youtube_embed(url)
    
    # Check for Vimeo
    if 'vimeo.com' in url:
        return vimeo_embed(url)
    
    # Return original if unknown platform
    return url


@register.filter(name='extract_video_id')
def extract_video_id(url):
    """
    Extract just the video ID from YouTube or Vimeo URL.
    
    Usage in template:
        {{ lesson.video_url|extract_video_id }}
    """
    if not url:
        return ''
    
    # YouTube patterns
    youtube_patterns = [
        r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})',
        r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/embed\/([a-zA-Z0-9_-]{11})',
        r'(?:https?:\/\/)?youtu\.be\/([a-zA-Z0-9_-]{11})',
        r'(?:https?:\/\/)?(?:www\.)?youtube-nocookie\.com\/embed\/([a-zA-Z0-9_-]{11})',
    ]
    
    for pattern in youtube_patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    # Vimeo pattern
    vimeo_pattern = r'(?:https?:\/\/)?(?:www\.)?vimeo\.com\/(\d+)'
    vimeo_match = re.search(vimeo_pattern, url)
    if vimeo_match:
        return vimeo_match.group(1)
    
    return ''

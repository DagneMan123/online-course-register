"""Utility functions for courses app"""
import re
from urllib.parse import urlparse, parse_qs


def extract_video_id(url):
    """
    Extract video ID from YouTube or Vimeo URL
    
    Supports:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    - https://vimeo.com/VIDEO_ID
    - https://www.youtube.com/embed/VIDEO_ID (already embedded)
    """
    if not url:
        return None
    
    # YouTube patterns
    youtube_patterns = [
        r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([a-zA-Z0-9_-]{11})',
        r'(?:https?://)?youtu\.be/([a-zA-Z0-9_-]{11})',
        r'(?:https?://)?(?:www\.)?youtube\.com/embed/([a-zA-Z0-9_-]{11})',
    ]
    
    for pattern in youtube_patterns:
        match = re.search(pattern, url)
        if match:
            return ('youtube', match.group(1))
    
    # Vimeo pattern
    vimeo_pattern = r'(?:https?://)?(?:www\.)?vimeo\.com/(\d+)'
    match = re.search(vimeo_pattern, url)
    if match:
        return ('vimeo', match.group(1))
    
    return None


def get_embed_url(url):
    """
    Convert video URL to embed URL with optimal parameters
    
    Returns:
    - YouTube: https://www.youtube-nocookie.com/embed/VIDEO_ID with parameters
    - Vimeo: https://player.vimeo.com/video/VIDEO_ID
    - Other: original URL
    """
    if not url:
        return None
    
    # If already an embed URL, extract video ID and rebuild with proper parameters
    if 'youtube.com/embed/' in url or 'youtube-nocookie.com/embed/' in url:
        # Extract video ID from embed URL
        match = re.search(r'/embed/([a-zA-Z0-9_-]{11})', url)
        if match:
            video_id = match.group(1)
            return f'https://www.youtube-nocookie.com/embed/{video_id}?rel=0&modestbranding=1&enablejsapi=1'
    
    video_info = extract_video_id(url)
    
    if not video_info:
        # If we can't parse it, return original URL
        return url
    
    platform, video_id = video_info
    
    if platform == 'youtube':
        # Use youtube-nocookie.com for privacy-enhanced mode
        # This helps with embedding restrictions
        return f'https://www.youtube-nocookie.com/embed/{video_id}?rel=0&modestbranding=1&enablejsapi=1'
    elif platform == 'vimeo':
        return f'https://player.vimeo.com/video/{video_id}'
    
    return url


def get_video_platform(url):
    """Determine video platform from URL"""
    if not url:
        return None
    
    video_info = extract_video_id(url)
    if video_info:
        return video_info[0]
    
    return None

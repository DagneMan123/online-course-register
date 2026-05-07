"""
Test script for YouTube embed URL conversion
Run this to verify the regex patterns work correctly
"""
import re

def get_youtube_embed_url(video_url):
    """
    Extract YouTube video ID and return embed URL.
    Same logic as in courses/models.py Lesson.get_youtube_embed_url()
    """
    if not video_url:
        return None
    
    # YouTube URL patterns
    youtube_patterns = [
        r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})',
        r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/embed\/([a-zA-Z0-9_-]{11})',
        r'(?:https?:\/\/)?youtu\.be\/([a-zA-Z0-9_-]{11})',
        r'(?:https?:\/\/)?(?:www\.)?youtube-nocookie\.com\/embed\/([a-zA-Z0-9_-]{11})',
    ]
    
    # Try each pattern
    for pattern in youtube_patterns:
        match = re.search(pattern, video_url)
        if match:
            video_id = match.group(1)
            # Return privacy-enhanced embed URL
            return f"https://www.youtube-nocookie.com/embed/{video_id}"
    
    # If no YouTube pattern matches, check for Vimeo
    vimeo_pattern = r'(?:https?:\/\/)?(?:www\.)?vimeo\.com\/(\d+)'
    vimeo_match = re.search(vimeo_pattern, video_url)
    if vimeo_match:
        video_id = vimeo_match.group(1)
        return f"https://player.vimeo.com/video/{video_id}"
    
    # If already an embed URL, return as is
    if '/embed/' in video_url or 'player.vimeo.com' in video_url:
        return video_url
    
    # Return None if no valid video URL found
    return None


# Test cases
test_cases = [
    {
        'input': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
        'expected': 'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ',
        'description': 'Standard YouTube URL'
    },
    {
        'input': 'https://youtu.be/dQw4w9WgXcQ',
        'expected': 'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ',
        'description': 'YouTube short URL'
    },
    {
        'input': 'https://www.youtube.com/embed/dQw4w9WgXcQ',
        'expected': 'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ',
        'description': 'YouTube embed URL'
    },
    {
        'input': 'https://vimeo.com/123456789',
        'expected': 'https://player.vimeo.com/video/123456789',
        'description': 'Vimeo URL'
    },
    {
        'input': 'http://youtube.com/watch?v=abc123def45',
        'expected': 'https://www.youtube-nocookie.com/embed/abc123def45',
        'description': 'HTTP YouTube URL (should convert to HTTPS)'
    },
]


if __name__ == '__main__':
    print('=' * 70)
    print('YouTube Embed URL Conversion Test')
    print('=' * 70)
    
    passed = 0
    failed = 0
    
    for i, test in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test['description']}")
        print(f"Input:    {test['input']}")
        
        result = get_youtube_embed_url(test['input'])
        print(f"Output:   {result}")
        print(f"Expected: {test['expected']}")
        
        if result == test['expected']:
            print("✅ PASS")
            passed += 1
        else:
            print("❌ FAIL")
            failed += 1
    
    print('\n' + '=' * 70)
    print(f"Results: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print('=' * 70)
    
    if failed == 0:
        print("✅ All tests passed! YouTube embed conversion is working correctly.")
    else:
        print(f"❌ {failed} test(s) failed. Please review the implementation.")

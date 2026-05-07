"""
Script to convert existing YouTube URLs to embed format
Run this script to update all existing lessons with YouTube URLs
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
django.setup()

from courses.models import Lesson
from courses.utils import get_embed_url

def convert_youtube_urls():
    """Convert all YouTube URLs in lessons to embed format"""
    
    print("🔄 Converting YouTube URLs to embed format...")
    print("-" * 60)
    
    # Get all lessons with video URLs
    lessons_with_videos = Lesson.objects.filter(
        content_type='video',
        video_url__isnull=False
    ).exclude(video_url='')
    
    total_lessons = lessons_with_videos.count()
    converted_count = 0
    already_embed_count = 0
    error_count = 0
    
    print(f"Found {total_lessons} lessons with video URLs")
    print()
    
    for lesson in lessons_with_videos:
        original_url = lesson.video_url
        
        try:
            # Check if already in embed format with parameters
            if 'youtube-nocookie.com/embed/' in original_url and '?rel=0' in original_url:
                already_embed_count += 1
                print(f"✓ Lesson '{lesson.title}' - Already in correct format")
                continue
            
            # Convert to embed format
            embed_url = get_embed_url(original_url)
            
            if embed_url != original_url:
                lesson.video_url = embed_url
                lesson.save()
                converted_count += 1
                print(f"✓ Lesson '{lesson.title}'")
                print(f"  FROM: {original_url}")
                print(f"  TO:   {embed_url}")
                print()
            else:
                already_embed_count += 1
                print(f"✓ Lesson '{lesson.title}' - No conversion needed")
        
        except Exception as e:
            error_count += 1
            print(f"✗ Error converting lesson '{lesson.title}': {str(e)}")
            print(f"  URL: {original_url}")
            print()
    
    print("-" * 60)
    print("📊 Conversion Summary:")
    print(f"  Total lessons: {total_lessons}")
    print(f"  Converted: {converted_count}")
    print(f"  Already correct: {already_embed_count}")
    print(f"  Errors: {error_count}")
    print()
    
    if converted_count > 0:
        print("✅ Conversion completed successfully!")
    elif already_embed_count == total_lessons:
        print("✅ All URLs are already in correct format!")
    else:
        print("⚠️ Some URLs could not be converted. Check errors above.")

if __name__ == '__main__':
    convert_youtube_urls()

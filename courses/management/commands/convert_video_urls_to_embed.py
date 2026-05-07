"""
Management command to convert existing YouTube/Vimeo URLs to embed format.

Usage:
    python manage.py convert_video_urls_to_embed
    python manage.py convert_video_urls_to_embed --dry-run  (preview changes without saving)
"""
from django.core.management.base import BaseCommand
from courses.models import Lesson
import re


class Command(BaseCommand):
    help = 'Convert existing YouTube and Vimeo URLs to embed format in the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview changes without actually updating the database',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be saved'))
        
        self.stdout.write('=' * 70)
        self.stdout.write('Converting Video URLs to Embed Format')
        self.stdout.write('=' * 70)
        
        # Get all lessons with video URLs
        lessons = Lesson.objects.filter(video_url__isnull=False).exclude(video_url='')
        total_lessons = lessons.count()
        
        if total_lessons == 0:
            self.stdout.write(self.style.WARNING('No lessons with video URLs found.'))
            return
        
        self.stdout.write(f'\nFound {total_lessons} lesson(s) with video URLs\n')
        
        converted_count = 0
        already_embed_count = 0
        skipped_count = 0
        
        for lesson in lessons:
            original_url = lesson.video_url
            
            # Check if already an embed URL
            if '/embed/' in original_url or 'player.vimeo.com' in original_url:
                already_embed_count += 1
                self.stdout.write(
                    f'  [{lesson.id}] {lesson.title[:40]}\n'
                    f'    ✓ Already embed format: {original_url}\n'
                )
                continue
            
            # Try to convert
            converted_url = self.convert_to_embed(original_url)
            
            if converted_url and converted_url != original_url:
                converted_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  [{lesson.id}] {lesson.title[:40]}')
                )
                self.stdout.write(f'    FROM: {original_url}')
                self.stdout.write(f'    TO:   {converted_url}\n')
                
                if not dry_run:
                    lesson.video_url = converted_url
                    lesson.save()
            else:
                skipped_count += 1
                self.stdout.write(
                    self.style.WARNING(f'  [{lesson.id}] {lesson.title[:40]}')
                )
                self.stdout.write(f'    ⚠ Could not convert: {original_url}\n')
        
        # Summary
        self.stdout.write('\n' + '=' * 70)
        self.stdout.write('SUMMARY')
        self.stdout.write('=' * 70)
        self.stdout.write(f'Total lessons checked: {total_lessons}')
        self.stdout.write(self.style.SUCCESS(f'Converted: {converted_count}'))
        self.stdout.write(f'Already embed format: {already_embed_count}')
        self.stdout.write(self.style.WARNING(f'Skipped (unknown format): {skipped_count}'))
        
        if dry_run:
            self.stdout.write('\n' + self.style.WARNING('DRY RUN - No changes were saved to database'))
            self.stdout.write('Run without --dry-run to apply changes')
        else:
            self.stdout.write('\n' + self.style.SUCCESS('✅ Database updated successfully!'))
        
        self.stdout.write('=' * 70)

    def convert_to_embed(self, url):
        """
        Convert YouTube or Vimeo URL to embed format.
        Returns the converted URL or None if format not recognized.
        """
        if not url:
            return None
        
        # YouTube URL patterns
        youtube_patterns = [
            r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})',
            r'(?:https?:\/\/)?youtu\.be\/([a-zA-Z0-9_-]{11})',
        ]
        
        # Try YouTube patterns
        for pattern in youtube_patterns:
            match = re.search(pattern, url)
            if match:
                video_id = match.group(1)
                return f"https://www.youtube-nocookie.com/embed/{video_id}"
        
        # Try Vimeo pattern
        vimeo_pattern = r'(?:https?:\/\/)?(?:www\.)?vimeo\.com\/(\d+)'
        vimeo_match = re.search(vimeo_pattern, url)
        if vimeo_match:
            video_id = vimeo_match.group(1)
            return f"https://player.vimeo.com/video/{video_id}"
        
        # If already embed format or unknown format, return as is
        return url

from django.core.management.base import BaseCommand
from django.utils.text import slugify
from courses.models import Course

class Command(BaseCommand):
    help = 'Fix and regenerate slugs for all courses'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be changed without making changes',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        courses = Course.objects.all()
        
        if not courses.exists():
            self.stdout.write(self.style.WARNING('No courses found in database.'))
            return
        
        self.stdout.write(f'Found {courses.count()} courses to check...\n')
        
        fixed_count = 0
        
        for course in courses:
            # Generate what the slug should be
            expected_slug = slugify(course.title)
            
            # Check if slug needs fixing
            if course.slug != expected_slug or not course.slug:
                old_slug = course.slug or '(empty)'
                
                if dry_run:
                    self.stdout.write(
                        f'WOULD FIX: "{course.title}"\n'
                        f'  Current slug: {old_slug}\n'
                        f'  New slug: {expected_slug}\n'
                    )
                else:
                    # Fix the slug
                    course.slug = ''  # Clear to trigger regeneration
                    course.save()  # This will generate unique slug
                    
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'FIXED: "{course.title}"\n'
                            f'  Old slug: {old_slug}\n'
                            f'  New slug: {course.slug}\n'
                        )
                    )
                
                fixed_count += 1
            else:
                self.stdout.write(
                    f'OK: "{course.title}" -> {course.slug}'
                )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'\nDRY RUN: {fixed_count} courses would be fixed.\n'
                    f'Run without --dry-run to apply changes.'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nCompleted! Fixed {fixed_count} course slugs.'
                )
            )
        
        # Show final course list
        self.stdout.write('\n' + '='*50)
        self.stdout.write('CURRENT COURSES:')
        self.stdout.write('='*50)
        
        for course in Course.objects.all():
            status_color = self.style.SUCCESS if course.status == 'published' else self.style.WARNING
            self.stdout.write(
                f'• {course.title}\n'
                f'  Slug: {course.slug}\n'
                f'  Status: {status_color(course.status)}\n'
                f'  URL: /courses/course/{course.slug}/\n'
            )
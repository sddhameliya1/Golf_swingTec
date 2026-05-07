from django.core.management.base import BaseCommand, CommandError
# from django.conf import settings

from api.models import Lesson, LessonGolfSwing

OUTPUT_IMAGE_EXT = 'jpg'
OUTPUT_IMAGE_CONTENT_TYPE = 'image/jpeg'

# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Update lesson golf swing table'

    def add_arguments(self, parser):
        pass
        # parser.add_argument('poll_ids', nargs='+', type=int)

    def handle(self, *args, **options):
        lessons = Lesson.objects.filter(golf_swing__isnull=False)
        for lesson in lessons:
            lesson_golf_swing = LessonGolfSwing.objects.create(
                lesson=lesson,
                golf_swing=lesson.golf_swing
            )
            print('save success: ', lesson_golf_swing)

from django.core.management.base import BaseCommand, CommandError
# from django.conf import settings

from api.models import Video
from api.helpers import save_video_thumb

OUTPUT_IMAGE_EXT = 'jpg'
OUTPUT_IMAGE_CONTENT_TYPE = 'image/jpeg'

# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Update old video have not thumb image'

    def add_arguments(self, parser):
        pass
        # parser.add_argument('poll_ids', nargs='+', type=int)

    def handle(self, *args, **options):
        videos = Video.objects.filter(path_thumb__in=['',None])
        for video in videos:
            save_video_thumb(video)

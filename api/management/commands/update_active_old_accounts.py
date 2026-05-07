from django.core.management.base import BaseCommand, CommandError
# from django.conf import settings

from django.contrib.auth.models import User

# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Update active all old accounts'

    def add_arguments(self, parser):
        pass
        # parser.add_argument('poll_ids', nargs='+', type=int)

    def handle(self, *args, **options):
        users = User.objects.filter(is_active=False)
        print(users)
        users.update(is_active=True)

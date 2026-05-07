from django.core.management.base import BaseCommand, CommandError
# from django.conf import settings
from django.contrib.auth.models import User


# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Merge duplicate user, emails lowercase'

    def add_arguments(self, parser):
        pass
        # parser.add_argument('poll_ids', nargs='+', type=int)

    def handle(self, *args, **options):
        users = User.objects.all().order_by('-date_joined')
        for user in users:
            print('-----', user.username, user.id)
            try:
                _new_email = user.email.lower()
                user.username = _new_email
                user.email = _new_email
                user.save()
                print('== success')
            except:
                user.delete()
                print('===== error')

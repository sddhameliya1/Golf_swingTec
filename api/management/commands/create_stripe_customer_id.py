from django.core.management.base import BaseCommand, CommandError
# from django.conf import settings

from api.models import Profile
from lib.stripe import create_customer

# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Create stripe customer_id save to profile'

    def add_arguments(self, parser):
        pass
        # parser.add_argument('poll_ids', nargs='+', type=int)

    def handle(self, *args, **options):
        profiles = Profile.objects.filter(stripe_customer_id__isnull=False)
        for profile in profiles:
            print('Profile: ', profile)
            try:
                metadata = {
                    'user_id': profile.user.id
                }
                customer = create_customer(email=profile.user.email, metadata=metadata)
                if customer:
                    customer_id = customer['id']
                    print('=> customer_id: ', customer_id)
                    profile.stripe_customer_id = customer_id
                    profile.save()
            except:
                pass

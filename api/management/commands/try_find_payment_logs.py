from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
# from django.conf import settings

from golf_swings.models import GolfSwingPaymentItem, GolfSwingPaymentLog

# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Try find payment log with stripe customer_id and subscription_id'

    def add_arguments(self, parser):
        parser.add_argument('customer_id', nargs='+')
        parser.add_argument('subscription_id', nargs='+')

    def handle(self, *args, **options):
        customer_id = options.get('customer_id', [])[0]
        subscription_id = options.get('subscription_id', [])[0]
        print('customer_id: ', customer_id)
        print('subscription_id: ', subscription_id)
        if customer_id and subscription_id:
            try:
                payment_log = GolfSwingPaymentLog.objects.get(
                    Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) & 
                    Q(user__profile__stripe_customer_id=customer_id) & 
                    Q(paypal_log__icontains=subscription_id) 
                    # & Q(ended_at__isnull=True)
                )
                print('--payment_log: ', payment_log.id)
            except GolfSwingPaymentLog.DoesNotExist:
                print('--payment_log does not exist')
                
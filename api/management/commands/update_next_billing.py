from django.core.management.base import BaseCommand, CommandError
# from django.conf import settings
import json
from datetime import datetime
from django.db.models import Q
from django.utils.timezone import now, timedelta

from golf_swings.models import GolfSwingPaymentLog, GolfSwingPaymentItem
from lib.stripe import upcoming_invoice

# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Update next billing for all payment'

    def add_arguments(self, parser):
        pass
        # parser.add_argument('poll_ids', nargs='+', type=int)

    def handle(self, *args, **options):
        golf_swing_payment_logs = GolfSwingPaymentLog.objects.filter(
            Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) & 
            Q(ended_at__isnull=True)
        )
        for payment_log in golf_swing_payment_logs:
            stripe_customer_id = payment_log.user.profile.stripe_customer_id
            stripe_log = json.loads(payment_log.paypal_log)
            subscription_id = stripe_log.get('id')
            if subscription_id and stripe_customer_id:
                _upcoming_invoice = upcoming_invoice(stripe_customer_id, subscription_id)
                next_time_billing = datetime.fromtimestamp(_upcoming_invoice['created'])
                # Update next_time_billing
                payment_log.next_time_billing = next_time_billing
                payment_log.save()
            
            

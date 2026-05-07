import json
from django.core.management.base import BaseCommand, CommandError
# from django.conf import settings
from django.db.models import Q
from datetime import datetime
from django.utils.timezone import make_aware

from golf_swings.models import GolfSwingPaymentItem, GolfSwingPaymentLog

# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Update start and end trial payment'

    def add_arguments(self, parser):
        pass
        # parser.add_argument('poll_ids', nargs='+', type=int)

    def handle(self, *args, **options):
        payment_logs = GolfSwingPaymentLog.objects.filter(
            Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE)
        )
        
        for payment_log in payment_logs:
            paypal_log = json.loads(payment_log.paypal_log)
            trial_start = paypal_log.get('trial_start')
            trial_end = paypal_log.get('trial_end')
            if trial_start and trial_end:
                print('=-=-=-payment_log', payment_log.id)
                trial_started_at = make_aware(datetime.fromtimestamp(trial_start))
                trial_ended_at = make_aware(datetime.fromtimestamp(trial_end))
                payment_log.trial_started_at = trial_started_at
                payment_log.trial_ended_at = trial_ended_at
                payment_log.save()
                print('=-=-=-trial_start', trial_start, trial_started_at)
                print('=-=-=-trial_end', trial_end, trial_ended_at)

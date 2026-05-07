from django.core.management.base import BaseCommand, CommandError
# from django.conf import settings
from django.utils.timezone import now, timedelta

from golf_swings.models import GolfSwingPaymentItem, GolfSwingPaymentLog, GolfSwingToken
from golf_swings.cron import add_monthly_token_job

# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Manual add token monthly'

    def add_arguments(self, parser):
        parser.add_argument('payment_logs_ids', nargs='+', type=int)

    def handle(self, *args, **options):
        for payment_logs_id in options['payment_logs_ids']:
            try:
                payment_log = GolfSwingPaymentLog.objects.get(pk=payment_logs_id)
                print('========', now())
                GolfSwingToken.objects.filter(payment=payment_log, used=False).update(used=True) # Update old token to used
                print('- Payment Log: ', payment_log.user)
                print('--- User: ', payment_log.user)
                _payment_item_token_item = payment_log.payment_type.payment_item_token_item.all()
                for payment_item_token in _payment_item_token_item:
                    token = payment_item_token.number_of_token
                    token_type = payment_item_token.token_type
                    if token_type.add_only_first_time == False:
                        print('--- Token type: ', token_type, token)
                        if token is not None and token > 0:
                            valid_till = now() + timedelta(days=30)
                            for i in range(token):
                                GolfSwingToken.objects.create(
                                    user=payment_log.user, 
                                    payment=payment_log, 
                                    valid_till=valid_till,
                                    token_type=token_type
                                )
            except GolfSwingPaymentLog.DoesNotExist:
                print('payment_logs_id "%s" does not exist' % payment_logs_id)
                
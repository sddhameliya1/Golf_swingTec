from django.core.management.base import BaseCommand, CommandError
# from django.conf import settings
import json
from datetime import datetime
from django.db.models import Q

from api.models import Profile
from golf_swings.models import GolfSwingPaymentLog, GolfSwingPaymentItem, GolfSwingPaymentLogItem
from lib.stripe import list_invoice, upcoming_invoice

# https://docs.djangoproject.com/en/3.2/howto/custom-management-commands/
class Command(BaseCommand):
    help = 'Update last payment by customer_id by payment_log_id'

    def add_arguments(self, parser):
        parser.add_argument('payment_log_id', nargs='?', type=int)

    def handle(self, *args, **options):
        payment_log_id = options['payment_log_id']
        # delete old GolfSwingPaymentLogItem by user_id
        GolfSwingPaymentLogItem.objects.filter(Q(payment_log__pk=payment_log_id)).delete()
        
        payment_logs = GolfSwingPaymentLog.objects.filter(
            Q(pk=payment_log_id),
            Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE)
        )
        for payment_log in payment_logs:
            print('payment_log', payment_log)
            stripe_customer_id = payment_log.user.profile.stripe_customer_id
            stripe_log = json.loads(payment_log.paypal_log)
            subscription_id = stripe_log.get('id')
            if subscription_id and stripe_customer_id:
                invoices = list_invoice(stripe_customer_id, subscription_id)
                invoices_datas = invoices.data
                if len(invoices_datas) > 0:
                    _first_invoice_item = invoices_datas[0]
                    # test = json.dumps(_first_invoice_item)
                    # print(test)
                    
                    # Update last_time_billing
                    try:
                        _first_invoice_item = invoices_datas[0]
                        _first_invoice_item__created = _first_invoice_item['created']
                        _last_time_billing = datetime.fromtimestamp(_first_invoice_item__created)
                        payment_log.last_time_billing = _last_time_billing
                        try:
                            # Update next_time_billing
                            _upcoming_invoice = upcoming_invoice(stripe_customer_id, subscription_id)
                            next_time_billing = datetime.fromtimestamp(_upcoming_invoice['created'])
                            payment_log.next_time_billing = next_time_billing
                        except:
                            pass
                        payment_log.save()
                    except GolfSwingPaymentLog.DoesNotExist:
                        print('=-=Payment log FIRST invoice does not exist-=-')
                        
                    # Add GolfSwingPaymentLogItem
                    for invoice in reversed(invoices_datas):
                        try:
                            _created = datetime.fromtimestamp(invoice['created'])
                            print('=====invoice _created', _created)
                            GolfSwingPaymentLogItem.objects.create(
                                payment_log=payment_log,
                                paid_at=_created,
                                log_data=json.dumps(invoice)
                            )
                        except GolfSwingPaymentLog.DoesNotExist:
                            print('=-=Payment log invoice does not exist-=-')
                
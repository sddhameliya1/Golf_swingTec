import json
from django.db.models import Q
from datetime import datetime
from django.utils.timezone import now, timedelta
from golf_swings.models import GolfSwingPaymentItem, GolfSwingPaymentLog, GolfSwingToken, GolfSwingPaymentLogItem
from dateutil.relativedelta import relativedelta
from lib.stripe import list_invoice, upcoming_invoice

def test_cron():
    print('========print', now())

# add token monthly for MEMBERSHIP_TYPE
def add_monthly_token_job():
    # yesterday = now() - timedelta(1)
    current_day = now()
    golf_swing_payment_logs = GolfSwingPaymentLog.objects.filter(
            Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) & 
            Q(ended_at__isnull=True) &
            Q(next_time_billing__date=current_day.date())
            # Q(started_at__lte=current_day) &
            # Q(started_at__day=current_day.day)
        )
    if len(golf_swing_payment_logs) > 0:
        print('========', current_day)
        for payment_log in golf_swing_payment_logs:
            GolfSwingToken.objects.filter(payment=payment_log, used=False).update(used=True) # Update old token to used

            print('Payment Log: ', payment_log.id)
            print('User: ', payment_log.user)
            _payment_item_token_item = payment_log.payment_type.payment_item_token_item.all()
            for payment_item_token in _payment_item_token_item:
                token = payment_item_token.number_of_token
                token_type = payment_item_token.token_type
                token_valid_in = payment_item_token.valid_in
                if token_type.add_only_first_time == False:
                    print('Token type: ', token_type, token)
                    if token is not None and token > 0:
                        valid_till = now() + timedelta(days=token_valid_in)
                        for i in range(token):
                            GolfSwingToken.objects.create(
                                user=payment_log.user, 
                                payment=payment_log, 
                                valid_till=valid_till,
                                token_type=token_type
                            )

            stripe_customer_id = payment_log.user.profile.stripe_customer_id
            stripe_log = json.loads(payment_log.paypal_log)
            subscription_id = stripe_log.get('id')
            if subscription_id and stripe_customer_id:
                
                # Update last_time_billing
                invoices = list_invoice(stripe_customer_id, subscription_id, 1)
                invoices_datas = invoices.data
                if len(invoices_datas) > 0:
                    _first_invoice_item = invoices_datas[0]
                    _first_invoice_item__created = _first_invoice_item['created']
                    last_time_billing = datetime.fromtimestamp(_first_invoice_item__created)
                    payment_log.last_time_billing = last_time_billing
                    payment_log.save()
                    print('Payment Log last_time_billing: ', last_time_billing)
                    
                    if _first_invoice_item:
                        GolfSwingPaymentLogItem.objects.create(
                            payment_log=payment_log,
                            paid_at=datetime.fromtimestamp(_first_invoice_item['created']),
                            log_data=json.dumps(_first_invoice_item)
                        )
                        print('GolfSwingPaymentLogItem last_time_billing: ', last_time_billing)
                        
                    

                # Update next_time_billing
                _upcoming_invoice = upcoming_invoice(stripe_customer_id, subscription_id)
                next_time_billing = datetime.fromtimestamp(_upcoming_invoice['created'])
                payment_log.next_time_billing = next_time_billing
                payment_log.save()                
                
            # # Update next_time_billing
            # next_time_billing = payment_log.next_time_billing + relativedelta(months=1)
            # payment_log.next_time_billing = next_time_billing
            # payment_log.save()
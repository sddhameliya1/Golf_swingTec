from django.utils.timezone import now, timedelta
import requests
import json
import os
from django.conf import settings

def cancel_subscription(data):
    token_data = get_access_token()
    if token_data is not None and 'access_token' in token_data:
        paypal_log = json.loads(data.paypal_log)
        if "subscriptionID" in paypal_log:
            subscriptionID = paypal_log['subscriptionID']
            url = "{base_url}billing/subscriptions/{sub_id}/cancel". format(base_url=os.getenv('PAYPAL_API_URL'),sub_id=subscriptionID)
            headers = {
                "Authorization": "{token_type} {access_token}".format(token_type=token_data['token_type'], access_token=token_data['access_token']),
                "Content-Type": "application/json"
            }
            r = requests.post(url, headers=headers)


# https://developer.paypal.com/docs/archive/adaptive-payments/ht-ap-basicPreapproval-curl-etc/
def AdaptivePayments_Preapproval(payment_item):
    token_data = get_access_token()
    if token_data is not None and 'access_token' in token_data:
        print('====token_data', token_data)
        startingDate = now().isoformat()
        endingDate = (now() + timedelta(7)).isoformat()
        send_data = {
            'returnUrl': "{base_url}/my-account/payment-options?AdaptivePayments_Preapproval=success". format(base_url=os.getenv('FRONTEND_URL')),   #For use if the customer proceeds with approval
            'cancelUrl': "{base_url}/my-account/payment-options?AdaptivePayments_Preapproval=cancel". format(base_url=os.getenv('FRONTEND_URL')),   #For use if the customer decides not to proceed with approval
            'startingDate': startingDate,   #First date on which the pre-approval is valid
            'endingDate': endingDate,    #Last date on which the pre-approval is valid
            'maxAmountPerPayment': float(payment_item.price),    #The maximum amount per payment under the pre-approval
            'maxNumberOfPayments': 1,    #The maximum number of payments under the pre-approval
            'maxTotalAmountOfAllPayments': float(payment_item.price),    #The max of all payments; must be less than, or equal to, $2,000 (or equivalent)
            'currencyCode': os.getenv('PAYPAL_CURRENCY_CODE_URL'),    #The currency, e.g. US dollars
            'requestEnvelope': {
                'errorLanguage': 'en_US'
            },
            'clientDetails': {
                'applicationId': token_data['app_id']
            },
        }
        url = "{base_url}AdaptivePayments/Preapproval". format(base_url=os.getenv('PAYPAL_SVCS_API_URL'))
        
        # https://support.oneeach.com/how-to-get-your-paypal-api-username-password-and-signature
        # http://help.giving.technology/en/articles/3858905-how-do-i-find-my-paypal-api-credentials
        headers = {
            "X-PAYPAL-SECURITY-USERID" : os.getenv('PAYPAL_SECURITY_USERID'),
            "X-PAYPAL-SECURITY-PASSWORD" : os.getenv('PAYPAL_SECURITY_PASSWORD'),
            "X-PAYPAL-SECURITY-SIGNATURE" : os.getenv('PAYPAL_SECURITY_SIGNATURE'),
            "X-PAYPAL-REQUEST-DATA-FORMAT" : "JSON",
            "X-PAYPAL-RESPONSE-DATA-FORMAT" : "JSON",
            "X-PAYPAL-APPLICATION-ID" : token_data['app_id']
        }
        jsonData = json.dumps(send_data)
        r = requests.post(url, data=jsonData, headers=headers)
        return r.json()

def get_access_token():
    url = "{base_url}oauth2/token". format(
        base_url=os.getenv('PAYPAL_API_URL'))
    jsonData = {
        "grant_type": "client_credentials"
    }
    r = requests.post(url, data=jsonData, auth=(
        os.getenv('PAYPAL_CLIENT_ID'), os.getenv('PAYPAL_SECRET'))).json()
    if 'access_token' in r:
        return r
    return None

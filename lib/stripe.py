import logging
import stripe
import json
import os
from django.conf import settings
from django.utils.timezone import now

stripe_errors_logs = logging.getLogger('stripe_errors_logs')
stripe_wedbooks_log = logging.getLogger('stripe_wedbooks_logs')

stripe.set_app_info(
  'golftec',
  version='0.0.1',
  url=''
)
stripe.api_version = '2020-08-27'
stripe.api_key = os.getenv('STRIPE_SECRET_KEY')

def write_error_log(action = '', message = ''):
  stripe_errors_logs.info('==========')
  stripe_errors_logs.info('- TIME: %s' % (now()))
  stripe_errors_logs.info('- ACTION: %s' % (action))
  stripe_errors_logs.info('- MESSAGE: %s' % (message))

# https://stripe.com/docs/webhooks/signatures
def webhook_construct_event(payload, sig_header):
  stripe_endpoint_secret = os.getenv('STRIPE_ENDPOINT_SECRET')
  event = None
  try:
      event = stripe.Webhook.construct_event(
        payload, sig_header, stripe_endpoint_secret
      )
  except ValueError as e:
      # Invalid payload
      stripe_wedbooks_log.info("--Invalid payload")
      raise e
  except stripe.error.SignatureVerificationError as e:
      # Invalid signature
      stripe_wedbooks_log.info("--Invalid signature")
      raise e
  return event

def create_customer(email, metadata):
  try:
    return stripe.Customer.create(email=email, metadata=metadata)
  except stripe.error.StripeError as e:
    write_error_log('create_customer', e.json_body['error'])
    raise e

def detail_customer(customer_id):
  try:
    return stripe.Customer.retrieve(customer_id)
  except stripe.error.StripeError as e:
    write_error_log('detail_customer', e.json_body['error'])
    raise e

def update_customer_default_payment_method(customer_id, invoice_settings):
  try:
    return stripe.Customer.modify(customer_id, invoice_settings=invoice_settings)
  except stripe.error.StripeError as e:
    write_error_log('update_customer_default_payment_method', e.json_body['error'])
    raise e

def detach_payment_method(payment_method_id):
  try:
    return stripe.PaymentMethod.detach(payment_method_id)
  except stripe.error.StripeError as e:
    write_error_log('detach_payment_method', e.json_body['error'])
    raise e

def list_payment_methods(customer_id, type="card"):
  try:
    return stripe.PaymentMethod.list(
      customer=customer_id,
      type=type,
    )
  except stripe.error.StripeError as e:
    write_error_log('list_payment_methods', e.json_body['error'])
    raise e

def list_customer_payment_methods(customer_id, type="card", limit=50):
  try:
    return stripe.Customer.list_payment_methods(
      customer_id,
      type=type,
      limit=limit,
    )
  except stripe.error.StripeError as e:
    write_error_log('list_customer_payment_methods', e.json_body['error'])
    raise e

def create_setup_intent(customer):
  try:
    setup_intent = stripe.SetupIntent.create(
      customer=customer
    )
    return setup_intent
  except stripe.error.StripeError as e:
    write_error_log('create_setup_intent', e.json_body['error'])
    raise e

def retrieve_setup_intent(setup_intent_id):
  try:
    return stripe.SetupIntent.retrieve(setup_intent_id)
  except stripe.error.StripeError as e:
    write_error_log('retrieve_setup_intent', e.json_body['error'])
    raise e

def create_payment_intent(customer_id, payment_method_id, amount, confirm=True):
  try:
    payment_intent = stripe.PaymentIntent.create(
      customer=customer_id,
      payment_method=payment_method_id,
      currency=os.getenv('STRIPE_CURRENCY_CODE', 'AUD'),
      amount=int(amount * 100),
      confirm=confirm
    )
    return payment_intent
  except stripe.error.StripeError as e:
    write_error_log('create_payment_intent', e.json_body['error'])
    raise e

def create_subscription(customer_id, price_id, trial_period_days="0"):
  try:
    return stripe.Subscription.create(
        customer=customer_id,
        # default_payment_method=default_payment_method,
        trial_period_days=trial_period_days,
        enable_incomplete_payments="false",
        off_session="true",
        collection_method="charge_automatically",
        items=[{
            'price': price_id,
            'quantity': 1
        }],
        # payment_behavior='default_incomplete',
        # expand=['latest_invoice.payment_intent'],
    )
  except stripe.error.StripeError as e:
    write_error_log('create_subscription', e.json_body['error'])
    raise e

def cancel_subscription(subscription_id):
  try:
    return stripe.Subscription.delete(subscription_id)
  except stripe.error.StripeError as e:
    write_error_log('cancel_subscription', e.json_body['error'])
    raise e

def setup_card_session(customer_id, return_url = settings.FRONTEND_SITE_URL, payment_item_id = None):
  try:
    payment_item_id_param = '&payment_item_id=%s' % payment_item_id if payment_item_id is not None else ''

    session = stripe.checkout.Session.create(
      payment_method_types=['card'],
      customer=customer_id,
      mode='setup',
      success_url='%s?type=success&session_id={CHECKOUT_SESSION_ID}%s' % (return_url, payment_item_id_param),
      cancel_url='%s?type=cancel' % (return_url),
    )
    return session
  except stripe.error.StripeError as e:
    write_error_log('setup_card_session', e.json_body['error'])
    raise e

def retrieve_session(session_id):
  try:
    return stripe.checkout.Session.retrieve(session_id)
  except stripe.error.StripeError as e:
    write_error_log('retrieve_session', e.json_body['error'])
    raise e

def attach_payment_method_to_customer(payment_method_id, customer_id):
  try:
    return stripe.PaymentMethod.attach(
      payment_method_id,
      customer=customer_id,
    )
  except stripe.error.StripeError as e:
    write_error_log('attach_payment_method_to_customer', e.json_body['error'])
    raise e

def list_subscription(customer_id):
  try:
    return stripe.Subscription.list(customer=customer_id)
  except stripe.error.StripeError as e:
    write_error_log('list_subscription', e.json_body['error'])
    raise e

  
def list_subscription_item(subscription_id):
  try:
    return stripe.SubscriptionItem.list(subscription=subscription_id)
  except stripe.error.StripeError as e:
    write_error_log('list_subscription_item', e.json_body['error'])
    raise e

  
  
def list_invoice(customer_id, subscription_id, limit = 10):
  try:
    return stripe.Invoice.list(customer=customer_id, subscription=subscription_id, limit=limit)
  except stripe.error.StripeError as e:
    write_error_log('list_invoice', e.json_body['error'])
    raise e
  
  
def upcoming_invoice(customer_id, subscription_id):
  try:
    return stripe.Invoice.upcoming(customer=customer_id, subscription=subscription_id)
  except stripe.error.StripeError as e:
    write_error_log('list_upcoming_invoice', e.json_body['error'])
    raise e

  
  
def retrieve_invoice(invoice_id):
  try:
    return stripe.Invoice.retrieve(invoice_id)
  except stripe.error.StripeError as e:
    write_error_log('list_upcoming_invoice', e.json_body['error'])
    raise e

  
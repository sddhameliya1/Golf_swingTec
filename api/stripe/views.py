import json
import logging
from django.utils.timezone import now
from datetime import datetime
from django.shortcuts import render
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User, Group, Permission
from django.db.models import Q
from api.models import PracticeMembership, LessonMembership, PaymentLog
from collections import OrderedDict
from api.permissions import IsMember

from api import status_http
from api.paypal_lib import AdaptivePayments_Preapproval
from golf_swings.models import GolfSwingPaymentItem, GolfSwingPaymentLog
from lib import stripe

stripe_wedbooks_log = logging.getLogger('stripe_wedbooks_logs')

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsMember])
def create_session(request):
    if request.method == 'POST':
        stripe_customer_id = get_or_create_stripe_customer_id(request)
        return_url = request.data.get('return_url')
        payment_item_id = request.data.get('payment_item_id')
        payment_intent = stripe.setup_card_session(stripe_customer_id, return_url, payment_item_id)
        return Response(payment_intent, status=status.HTTP_200_OK)

    return Response({'detail': 'Method not allow'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsMember])
def create_setup_intent(request):
    if request.method == 'POST':
        stripe_customer_id = get_or_create_stripe_customer_id(request)
        setup_intent = stripe.create_setup_intent(customer=stripe_customer_id)
        return Response(setup_intent, status=status.HTTP_200_OK)

    return Response({'detail': 'Not Found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsMember])
def update_default_payment_method_by_session_id(request):
    if request.method == 'POST':
        stripe_customer_id = get_or_create_stripe_customer_id(request)
        session_id = request.data.get('session_id')
        if session_id is not None:
            retrieve_session = stripe.retrieve_session(session_id)
            if 'setup_intent' in retrieve_session:
                setup_intent = retrieve_session.get('setup_intent')
                retrieve_setup_intent = stripe.retrieve_setup_intent(setup_intent)
                if 'payment_method' in retrieve_setup_intent:
                    payment_method_id = retrieve_setup_intent.get('payment_method')
                    invoice_settings = {
                        "default_payment_method": payment_method_id
                    }
                    update_customer_default_payment_method = stripe.update_customer_default_payment_method(stripe_customer_id, invoice_settings)
                    return Response(update_customer_default_payment_method, status=status.HTTP_200_OK)

    return Response({'detail': 'Method not allow'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsMember])
def update_default_payment_method(request):
    if request.method == 'POST':
        stripe_customer_id = get_or_create_stripe_customer_id(request)
        default_payment_method = request.data.get('payment_method_id')
        if default_payment_method is not None:
            try:
                invoice_settings = {
                    "default_payment_method": default_payment_method
                }
                update_customer_default_payment_method = stripe.update_customer_default_payment_method(stripe_customer_id, invoice_settings)
                return Response(update_customer_default_payment_method, status=status.HTTP_200_OK)
            except Exception as e:
                _message = e.json_body['error']['message']
                _message = "Stripe: %s" % (_message) if _message else 'Can not update default payment method'
                return Response({'detail': _message}, status=status.HTTP_404_NOT_FOUND)

    return Response({'detail': 'Method not allow'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsMember])
def detach_payment_method(request):
    if request.method == 'POST':
        payment_method_id = request.data.get('payment_method_id')
        if payment_method_id is not None:
            try:
                detach_payment_method = stripe.detach_payment_method(payment_method_id)
                return Response(detach_payment_method, status=status.HTTP_200_OK)
            except Exception as e:
                _message = e.json_body['error']['message']
                _message = "Stripe: %s" % (_message) if _message else 'Can not detach payment method'
                return Response({'detail': _message}, status=status.HTTP_404_NOT_FOUND)

    return Response({'detail': 'Method not allow'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsMember])
def create_payment_intent(request):
    if request.method == 'POST':
        current_user = request.user
        payment_item_id = request.data.get('payment_item_id')
        try:
            payment_item = GolfSwingPaymentItem.objects.get(pk=payment_item_id)
            stripe_customer_id = get_or_create_stripe_customer_id(request)
            
            # =====
            # GET OR UPDATE CUSTOMER DEFAULT PAYMENT METHOD
            # =====
            payment_method_id = None
            try:
                detail_customer = stripe.detail_customer(stripe_customer_id)
                if detail_customer:
                    # get default payment method in customer
                    payment_method_id = detail_customer['invoice_settings']['default_payment_method']
                    if payment_method_id is None: # get list if default payment method is none
                        _list_customer_payment_methods = stripe.list_customer_payment_methods(stripe_customer_id)
                        if len(_list_customer_payment_methods['data']) > 0:
                            first_payment_method_id = _list_customer_payment_methods['data'][0]['id']
                            if first_payment_method_id is None:
                                return Response({'detail': 'First payment method list none'}, status=status.HTTP_402_PAYMENT_REQUIRED)
                            else:
                                payment_method_id = first_payment_method_id
                                # update default payment method
                                invoice_settings = {
                                    "default_payment_method": payment_method_id
                                }
                                stripe.update_customer_default_payment_method(stripe_customer_id, invoice_settings)
                        else:
                            return Response({'detail': 'Payment method list empty'}, status=status.HTTP_402_PAYMENT_REQUIRED)
            except Exception as e:
                _message = e.json_body['error']['message']
                _message = "Stripe: %s" % (_message) if _message else 'User has not registered customer on Stripe'
                return Response({'detail': _message}, status=status.HTTP_404_NOT_FOUND)
            # =====
            # END -- GET OR UPDATE CUSTOMER DEFAULT PAYMENT METHOD
            # =====
            
            # Return if no defaut payment method
            if payment_method_id is None:
                return Response({'detail': 'Payment method ID not found'}, status=status.HTTP_404_NOT_FOUND)
            # ========================
            # START 
            # ========================
            
            if payment_item.type == GolfSwingPaymentItem.MEMBERSHIP_TYPE:
                price_id = payment_item.stripe_price_id
                get_membership_logs = GolfSwingPaymentLog.get_membership_logs(current_user).count()
                # trial_period_days = 7 if get_membership_logs == 0 else 0 # free 7 day if first time 
                trial_period_days = 0
                try:
                    subscription = stripe.create_subscription(stripe_customer_id, price_id, trial_period_days)
                    return Response(subscription, status=status.HTTP_200_OK)
                except Exception as e:
                    _message = e.json_body['error']['message']
                    _message = "Stripe: %s" % (_message) if _message else 'Can not create subscription'
                    return Response({'detail': _message}, status=status.HTTP_404_NOT_FOUND)

            if payment_item.type == GolfSwingPaymentItem.ON_DEMAND_TYPE:
                try:
                    payment_intent = stripe.create_payment_intent(stripe_customer_id, payment_method_id, payment_item.price)
                    return Response(payment_intent, status=status.HTTP_200_OK)
                except Exception as e:
                    _message = e.json_body['error']['message']
                    _message = "Stripe: %s" % (_message) if _message else 'Can not create payment intent'
                    return Response({'detail': _message}, status=status.HTTP_404_NOT_FOUND)

        except GolfSwingPaymentItem.DoesNotExist:
            return Response({'detail': 'Payment Item Not Found'}, status=status.HTTP_404_NOT_FOUND)

    return Response({'detail': 'Method not allow'}, status=status.HTTP_404_NOT_FOUND)

def get_or_create_stripe_customer_id(request):
    current_user = request.user
    profile = current_user.profile
    metadata = {
        'user_id': current_user.id
    }
    stripe_customer_id = profile.stripe_customer_id
    if stripe_customer_id is None:
        customer = stripe.create_customer(email=current_user.email, metadata=metadata)
        stripe_customer_id = customer['id']
        profile.stripe_customer_id = stripe_customer_id
        profile.save()
    return stripe_customer_id

# /api/stripe/webhooks/
@api_view(['POST'])
def webhooks(request):
    if request.method == 'POST':
        payload = request.body
        sig_header = request.META['HTTP_STRIPE_SIGNATURE']
        event = stripe.webhook_construct_event(payload, sig_header)
        if event is None:
            return Response({'detail': 'Event is none'}, status=status.HTTP_200_OK)
        # event = payload

        # Handle the event
        # ===========
        # PAYMENT FAIL
        # ===========
        PAYMENT_FAIL_EVENTS = [
            'subscription_schedule.canceled', 
            'subscription_schedule.aborted', 
            'customer.subscription.deleted',
            'payment_intent.payment_failed',
            'charge.failed',
        ]
        if event['type'] in PAYMENT_FAIL_EVENTS:
            stripe_wedbooks_log.info("====START======")
            stripe_wedbooks_log.info("======= Start webhooks (PAYMENT FAIL) ======= at %s === in trigger ['subscription_schedule.canceled', 'subscription_schedule.aborted', 'customer.subscription.deleted']" % (now()))
            subscription_schedule = event['data']['object']
            customer_id = subscription_schedule['customer']
            
            # PAYMENT INTENT FAIL:
            if event['type'] in [PAYMENT_FAIL_EVENTS[3], PAYMENT_FAIL_EVENTS[4]]:
                stripe_wedbooks_log.info('- [payment_intent.payment_failed, charge.failed] customer_id: %s' % (customer_id))
                payment_log = GolfSwingPaymentLog.objects.filter(
                    Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) & 
                    Q(user__profile__stripe_customer_id=customer_id) &
                    Q(paypal_log__icontains=customer_id) &
                    Q(ended_at__isnull=True)
                ).last()
                if payment_log is not None:
                    stripe_wedbooks_log.info('- Payment log id: {}'.format(payment_log.id))
                    payment_log.ended_at = now()
                    payment_log.save()
                    stripe_wedbooks_log.info('- Updated end at')
                    stripe_wedbooks_log.info("=====END=====\n")
                    return Response({'detail': 'Update payment log id: {}' . format(payment_log.id)}, status=status.HTTP_200_OK)
                else:
                    stripe_wedbooks_log.info('- Payment log Not Found')
                    stripe_wedbooks_log.info("=====END=====\n")
                    return Response({'detail': 'Payment log Not Found'}, status=status.HTTP_200_OK)
            else:
                subscription_id = subscription_schedule['id']
                stripe_wedbooks_log.info('- [subscription_schedule.canceled, subscription_schedule.aborted, customer.subscription.deleted] subscription_id: %s, customer_id: %s' % (subscription_id, customer_id))
                try:
                    payment_log = GolfSwingPaymentLog.objects.get(
                        Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) & 
                        Q(user__profile__stripe_customer_id=customer_id) & 
                        Q(paypal_log__icontains=subscription_id) 
                        # & Q(ended_at__isnull=True)
                    )
                    stripe_wedbooks_log.info('- Payment log id: {}'.format(payment_log.id))
                    payment_log.ended_at = now()
                    payment_log.save()
                    stripe_wedbooks_log.info('- Updated end at')
                    stripe_wedbooks_log.info("=====END=====\n")
                    return Response({'detail': 'Update payment log id: {}' . format(payment_log.id)}, status=status.HTTP_200_OK)
                except GolfSwingPaymentLog.DoesNotExist:
                    stripe_wedbooks_log.info('- Payment log Not Found')
                    stripe_wedbooks_log.info("=====END=====\n")
                    return Response({'detail': 'Payment log Not Found'}, status=status.HTTP_200_OK)


        # ===========
        # PAYMENT SUCCESS
        # ===========
        if event['type'] in ['payment_intent.succeeded', 'subscription_schedule.released', 'subscription_schedule.completed', 'subscription_schedule.created']:
            stripe_wedbooks_log.info("====START======")
            stripe_wedbooks_log.info("======= Start webhooks (PAYMENT SUCCESS) ======= at %s === in trigger ['payment_intent.succeeded', 'subscription_schedule.released', 'subscription_schedule.completed', 'subscription_schedule.created']" % (now()))

            # PAYMENT INTENT:
            if event['type'] == 'payment_intent.succeeded':
                payment_intent = event['data']['object']
                if payment_intent['charges']['data'][0]['paid'] == True and payment_intent['charges']['data'][0]['status'] == 'succeeded':
                    try:
                        customer_id = payment_intent['customer']
                        payment_intent_id = payment_intent['id']
                        stripe_wedbooks_log.info('- payment_intent_id: %s, customer_id: %s' % (payment_intent_id, customer_id))
                        payment_log = GolfSwingPaymentLog.objects.get(
                            Q(payment_type__type=GolfSwingPaymentItem.ON_DEMAND_TYPE) & 
                            Q(user__profile__stripe_customer_id=customer_id) & 
                            Q(paypal_log__icontains=payment_intent_id) 
                            # & Q(paid_at__isnull=True)
                        )
                        stripe_wedbooks_log.info('- Payment log id: {}'.format(payment_log.id))
                        payment_log.paid_at = datetime.fromtimestamp(payment_intent['created'])
                        payment_log.save()
                        stripe_wedbooks_log.info('- Updated paid at')
                        stripe_wedbooks_log.info("=====END=====\n")
                        return Response({'detail': 'Update payment log id: {}' . format(payment_log.id)}, status=status.HTTP_200_OK)
                    except GolfSwingPaymentLog.DoesNotExist:
                        stripe_wedbooks_log.info('- Payment log Not Found')
                        stripe_wedbooks_log.info("=====END=====\n")
                        return Response({'detail': 'Payment log Not Found'}, status=status.HTTP_200_OK)
            # SUPSCRIPTION:
            if event['type'] in ['subscription_schedule.released', 'subscription_schedule.completed', 'subscription_schedule.created']:
                subscription_schedule = event['data']['object']
                if subscription_schedule['status'] == 'active':
                    subscription_id = subscription_schedule['id']
                    customer_id = subscription_schedule['customer']
                    stripe_wedbooks_log.info('- subscription_id: %s, customer_id: %s' % (subscription_id, customer_id))
                    try:
                        payment_log = GolfSwingPaymentLog.objects.get(
                            Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) & 
                            Q(user__profile__stripe_customer_id=customer_id) & 
                            Q(paypal_log__icontains=subscription_id) 
                            # & Q(paid_at__isnull=True)
                        )
                        stripe_wedbooks_log.info('- Payment log id: {}'.format(payment_log.id))
                        payment_log.paid_at = datetime.fromtimestamp(payment_intent['created'])
                        payment_log.save()
                        stripe_wedbooks_log.info('- Updated Paid at')
                        stripe_wedbooks_log.info("=====END=====\n")
                        return Response({'detail': 'Update payment log id: {}' . format(payment_log.id)}, status=status.HTTP_200_OK)
                    except GolfSwingPaymentLog.DoesNotExist:
                        stripe_wedbooks_log.info('- Payment log Not Found')
                        stripe_wedbooks_log.info("=====END=====\n")
                        return Response({'detail': 'Payment log Not Found'}, status=status.HTTP_200_OK)


        return Response({'detail': 'Unhandled event type {}'.format(event['type'])}, status=status.HTTP_400_BAD_REQUEST)

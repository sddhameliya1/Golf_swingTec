
from django.conf.urls import url, include
from django.urls import path

from .views import *

urlpatterns = [
    path('update-default-payment-method-by-session-id/', update_default_payment_method_by_session_id, name='update-default-payment-method-by-session-id'),
    path('update-default-payment-method/', update_default_payment_method, name='update-default-payment-method'),
    path('detach-payment-method/', detach_payment_method, name='detach-payment-method'),
    path('create-setup-intent/', create_setup_intent, name='create-setup-intent'),
    path('purchase/', create_payment_intent, name='create-payment-intent'),
    path('create-session/', create_session, name='create-session'),
    path('webhooks/', webhooks, name='webhooks'),
]
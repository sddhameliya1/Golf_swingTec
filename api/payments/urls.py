
from django.conf.urls import url, include
from django.urls import path

from rest_framework import permissions

from .views import get_practice_membership_list, get_lesson_membership_list, PaymentLogsViewSet, payment_paypal

payment_log_list = PaymentLogsViewSet.as_view({
    'get': 'list', # Get lists
    'post': 'create' # Create new 
})

create_adaptive_payments = PaymentLogsViewSet.as_view({
    'post': 'create_adaptive_payments'
})

payment_log_detail = PaymentLogsViewSet.as_view({
    'get': 'retrieve', # Get detail by id
    'put': 'update', # Update by id
    # 'patch': 'partial_update',
    # 'delete': 'destroy'
})

urlpatterns = [
    path('get-practice-membership/', get_practice_membership_list),
    path('get-lesson-membership/', get_lesson_membership_list),
    path('payment-logs/', payment_log_list, name='payment-logs'),
    path('payment-logs/create-adaptive-payments/', create_adaptive_payments, name='create-adaptive-payments'),
    path('payment-logs/<int:pk>/', payment_log_detail, name='payment-logs-detail'),
    path('paypal-webhook/', payment_paypal, name='payment-logs-detail'),
]
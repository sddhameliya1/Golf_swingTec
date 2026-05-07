
from django.conf.urls import url, include
from django.urls import path

from rest_framework import permissions

from .views import GolfSwingViewSet, PaymentLogsViewSet, GolfSwingTokenViewSet

golf_swings_list = GolfSwingViewSet.as_view({
    'get': 'list', # Get lists
    'post': 'create'
})

golf_swings_detail = GolfSwingViewSet.as_view({
    'get': 'retrieve', # get detail
    'put': 'update', # update
    'delete': 'destroy', # delete
})

golf_swings_submit = GolfSwingViewSet.as_view({
    'post': 'golf_swing_submit'
})

delete_swings_video = GolfSwingViewSet.as_view({
    'delete': 'delete_swings_video'
})

get_last_draft = GolfSwingViewSet.as_view({
    'get': 'get_last_draft'
})

golf_swing_get_all = GolfSwingViewSet.as_view({
    'get': 'golf_swing_get_all'
})

get_payment_items = GolfSwingViewSet.as_view({
    'get': 'get_payment_items'
})

# ==========

payment_log_list = PaymentLogsViewSet.as_view({
    'get': 'list', # Get lists
    'post': 'create' # Create new 
})

payment_log_detail = PaymentLogsViewSet.as_view({
    'get': 'retrieve', # Get detail by id
    'put': 'update', # Update by id
})

# ==========

golf_swing_token_list = GolfSwingTokenViewSet.as_view({
    'get': 'list', # Get lists
    # 'post': 'create' # Create new 
})

golf_swing_token_detail = GolfSwingTokenViewSet.as_view({
    'get': 'retrieve', # Get detail by id
    'put': 'update', # Update by id
})

golf_swing_tokens = GolfSwingTokenViewSet.as_view({
    'post': 'add_more_tokens' # Create new 
})

golf_swing_tokens_type = GolfSwingTokenViewSet.as_view({
    'get': 'get_all_token_type' # Create new 
})

urlpatterns = [
    path('golf-swings/', golf_swings_list, name = 'golf_swings'),
    path('golf-swings/get-last-draft/', get_last_draft, name = 'get_last_draft'),
    path('golf-swings/get-all/', golf_swing_get_all, name = 'golf_swing_get_all'),
    path('golf-swings/<int:pk>/', golf_swings_detail, name = 'golf_swings_detail'),
    path('golf-swings/submit-swings/<int:pk>/', golf_swings_submit, name = 'golf_swing_submit'),
    path('golf-swings/delete-swings-video/<int:pk>/', delete_swings_video, name = 'delete_swings_video'),

    path('golf-swings/get-payment-items/', get_payment_items, name = 'get_payment_items'),
    path('golf-swings/payment-logs/', payment_log_list, name='payment-logs'),
    path('golf-swings/payment-logs/<int:pk>/', payment_log_detail, name='payment-logs-detail'),

    path('golf-swings/tokens/', golf_swing_token_list, name = 'golf_swing_token_list'),
    path('golf-swings/tokens/get-all-type/', golf_swing_tokens_type, name = 'golf_swing_tokens_type'),
    path('golf-swings/tokens/<int:pk>/', golf_swing_token_detail, name = 'golf_swing_token_detail'),
    path('golf-swings/tokens/add-more/', golf_swing_tokens, name = 'golf_swing_tokens'),
]

from django.conf.urls import url, include
from django.urls import path

from rest_framework import permissions

from .views import  PaymentLogVideoCourseViewSet, VideoCoursePriceViewSet

payment_log_list = PaymentLogVideoCourseViewSet.as_view({
    'get': 'list', # Get lists
    'post': 'create'
})

video_course_price = VideoCoursePriceViewSet.as_view({
    'get': 'list', # Get lists
})

urlpatterns = [
    path('payment-logs/', payment_log_list, name='payment-logs'),
    path('video-course-price/', video_course_price, name='video_course_price'),
]
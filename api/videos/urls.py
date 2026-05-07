
from django.conf.urls import url, include
from django.urls import path

from rest_framework import permissions

from .views import CategoryViewSet, VideoViewSet, upload_video_library

category_list = CategoryViewSet.as_view({
    'get': 'list', # Get lists
})
category_detail = CategoryViewSet.as_view({
    'get': 'retrieve', # get detail
})

video_list = VideoViewSet.as_view({
    'get': 'list', # Get lists
    'post': 'create'
})

video_list_all = VideoViewSet.as_view({
    'get': 'get_all_video',
})

video_detail = VideoViewSet.as_view({
    'get': 'retrieve', # get detail
    'put': 'update', # update
    'delete': 'destroy', # delete
})

urlpatterns = [
    path('categories/', category_list),
    path('categories/<slug:slug>/', category_detail, name = 'categories_detail'),
    path('videos/', video_list, name = 'video_list'),
    path('videos/get-all-video/', video_list_all, name = 'get_all_video_list'),
    path('videos/<slug:slug>/', video_list, name = 'video_list_by_category_slug'),
    path('video/<slug:slug>/', video_detail, name = 'video_detail'),
    path('video-library/ck-editor-upload/', upload_video_library),
]
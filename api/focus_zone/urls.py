
from django.conf.urls import url, include
from django.urls import path

from rest_framework import permissions

from .views import *

# ========== FocusZone
# list - create
focus_zone = FocusZoneViewSet.as_view({
    'get': 'list',
    # 'post': 'create'
})

focus_zone_detail = FocusZoneViewSet.as_view({
    'get': 'retrieve', # Get detail by id
    # 'put': 'update', # Update by id
    # 'delete': 'destroy'
})

# ========== VideoLibrary
# list - create
focus_zone_library = VideoLibraryViewSet.as_view({
    'get': 'list',
    # 'post': 'create'
})

focus_zone_library_detail = VideoLibraryViewSet.as_view({
    'get': 'retrieve', # Get detail by id
    # 'put': 'update', # Update by id
    # 'delete': 'destroy'
})

# ========== FocusZoneVideo
# list - create
focus_zone_video = FocusZoneVideoViewSet.as_view({
    'get': 'list',
    # 'post': 'create'
})

focus_zone_video_detail = FocusZoneVideoViewSet.as_view({
    'get': 'retrieve', # Get detail by id
    # 'put': 'update', # Update by id
    # 'delete': 'destroy'
})

# ========== FocusZoneVideoLibraryViewSet
# list - create
focus_zone_video_library = FocusZoneVideoLibraryViewSet.as_view({
    'get': 'list',
    # 'post': 'create'
})

# ======================== 
urlpatterns = [
    path('', focus_zone, name='focus_zone'),
    path('library/', focus_zone_library, name='focus_zone_library'),
    path('video/', focus_zone_video, name='focus_zone_video'),
    path('video-library/', focus_zone_video_library, name='focus_zone_video_library'),
]
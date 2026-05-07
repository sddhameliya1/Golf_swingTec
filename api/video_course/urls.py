
from django.conf.urls import url, include
from django.urls import path
from .views import *

category_course_list = CategoryCourseViewSet.as_view({
    'get': 'list', # Get lists
})

video_course_list = VideoViewSet.as_view({
    'get': 'list', # Get lists
})

list_all_tracking_video_by_category_api = VideoCourseTrackingViewSet.as_view({
    'get': 'list_all_tracking_video_by_category_api', 
})
add_track_view_video_api = VideoCourseTrackingViewSet.as_view({
    'post': 'add_track_view_video_api'
})
update_percent_track_view_video_api = VideoCourseTrackingViewSet.as_view({
    'post': 'update_percent_track_view_video_api'
})


urlpatterns = [
    path('category-video-courses/', category_course_list),
    path('video-courses/<slug:slug>/', video_course_list, name = 'video_course_list_by_category_slug'),
    path('list-all-tracking-video-by-category-api/<int:category_video_course_id>', list_all_tracking_video_by_category_api),
    path('add-track-view-video-api/', add_track_view_video_api),
    path('update-percent-track-view-video-api/', update_percent_track_view_video_api),
]
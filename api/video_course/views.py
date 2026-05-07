from django.shortcuts import render
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User, Group, Permission
from rest_framework.pagination import PageNumberPagination
from rest_framework import viewsets
from django.shortcuts import get_object_or_404
import re
from api.models import CategoryCourse, VideoCourse, VideoCourseTracking
from .serializers import CategoryCourseSerializer, VideoCourseListSerializer, VideoCourseTrackingSerializer
from api import status_http
from api.permissions import IsCoachMember

class CategoryCourseViewSet(viewsets.ModelViewSet):
    default_serializer_class = CategoryCourseSerializer 
    permission_classes = [IsCoachMember]
    lookup_field = 'slug'

    def list(self, request, *args, **kwargs):
        try:
            queryset = CategoryCourse.objects.all().order_by('name')            
            serializer_query = CategoryCourseSerializer(queryset, many=True)
            return Response(serializer_query.data, status=status.HTTP_200_OK)
        except Exception as e:
            print("Exception Category video course: ", e)
            return Response({"data":"Bad request"}, status=status.HTTP_400_BAD_REQUEST)
    
class VideoViewSet(viewsets.ModelViewSet):
    serializer_class = VideoCourseListSerializer
    permission_classes = [IsCoachMember]
    lookup_field = 'slug'

    def list(self, request, *args, **kwargs):
        try:
            slug = self.kwargs['slug']
            category = CategoryCourse.objects.filter(slug=slug).first()
            queryset = VideoCourse.objects.filter(category_course=category).order_by('created_at')
            data = {}
            data['category'] = CategoryCourseSerializer(category).data
            serializer = VideoCourseListSerializer(queryset, many=True)
            data['list_video'] = serializer.data
            return Response(data, status=status.HTTP_200_OK)
        except Exception as e:
            print("Exception Video Course: ",e)
            return Response({"data":"Bad request"}, status=status.HTTP_400_BAD_REQUEST)

# laulv=====================================

class VideoCourseTrackingViewSet(viewsets.ModelViewSet):
    serializer_class = VideoCourseTrackingSerializer 
    permission_classes = [IsCoachMember]

    def get_queryset(self):
        return User.objects.all()
    
    @action(methods=["GET"], detail=False, url_path="list_all_tracking_video_by_category_api", url_name="list_all_tracking_video_by_category_api")
    def list_all_tracking_video_by_category_api(self, request, *args, **kwargs):
        category_video_course_id = kwargs["category_video_course_id"]
        queryset = VideoCourseTracking.objects.filter(user=request.user, category_course_id=category_video_course_id)
        serializer_query = self.serializer_class(queryset, many=True)
        return Response(serializer_query.data, status=status.HTTP_200_OK)

    @action(methods=["POST"], detail=False, url_path="add_track_view_video_api", url_name="add_track_view_video_api")
    def add_track_view_video_api(self, request, *args, **kwargs):
        try:
            serializer = self.serializer_class(data=request.data)
            # print("VideoCourseTrackingViewSet_add_track_view_video_api: ", serializer)
            if serializer.is_valid():
                tracked = serializer.save(request)
                if tracked:
                    data = {}
                    data['message'] = 'Add successfully!'
                    return Response(data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as error:
            print("VideoCourseTrackingViewSet_add_track_view_video_api: ", error)
        return Response({'error': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)

    @action(methods=["POST"], detail=False, url_path="update_percent_track_view_video_api", url_name="update_percent_track_view_video_api")
    def update_percent_track_view_video_api(self, request, *args, **kwargs):
        try:
            serializer = self.serializer_class(data=request.data)
            # print("VideoCourseTrackingViewSet_add_track_view_video_api: ", serializer)
            if serializer.is_valid():
                tracked = serializer.update(request)
                if tracked:
                    data = {}
                    data['message'] = 'Update successfully!'
                    return Response(data, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as error:
            print("VideoCourseTrackingViewSet_update_percent_track_view_video_api: ", error)
        return Response({'error': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)    

# laulv end=================================
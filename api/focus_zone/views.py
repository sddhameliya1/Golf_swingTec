from django.shortcuts import render
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User, Group, Permission
from django.db.models import Q
from collections import OrderedDict
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.pagination import PageNumberPagination
from rest_framework import viewsets
from datetime import datetime
from django.utils.timezone import now, timedelta

import re

from api.custom_pagination import LibraryCustomPagination
from focus_zone.models import *
from .serializers import *
from api import status_http
from api.permissions import IsCoach, IsMember, IsCoachMember

# =========================
# FocusZone 
# =========================
class FocusZoneViewSet(viewsets.ModelViewSet):
    queryset = FocusZone.objects.all()
    serializer_class = FocusZoneSerializer
    pagination_class = None
    permission_classes = [IsAuthenticated, IsCoach]

# =========================
# VideoLibrary 
# =========================
class VideoLibraryViewSet(viewsets.ModelViewSet):
    queryset = VideoLibrary.objects.all()
    serializer_class = VideoLibrarySerializer
    permission_classes = [IsAuthenticated, IsCoach]
    pagination_class = None

# =========================
# FocusZoneVideoLibrary 
# =========================
class FocusZoneVideoLibraryViewSet(viewsets.ModelViewSet):
    queryset = FocusZoneVideoLibrary.objects.all()
    serializer_class = FocusZoneVideoLibrarySerializer
    permission_classes = [IsAuthenticated, IsCoach]
    pagination_class = None
    
    def get_queryset(self):
        queryset = FocusZoneVideoLibrary.objects.all()
        
        q_focus_zone = self.request.GET.get('focus_zone', None)
        if q_focus_zone is not None:
            queryset = queryset.filter(Q(focus_zone=q_focus_zone))
        
        q_focus_zone_library = self.request.GET.get('focus_zone_library', None)
        if q_focus_zone_library is not None:
            queryset = queryset.filter(Q(focus_zone_library=q_focus_zone_library))
        
        q_focus_zone_video = self.request.GET.get('focus_zone_video', None)
        if q_focus_zone_video is not None:
            queryset = queryset.filter(Q(focus_zone_video=q_focus_zone_video))
        
        queryset = queryset.order_by('-created_at').distinct()
        return queryset

# =========================
# FocusZoneVideo 
# =========================
class FocusZoneVideoViewSet(viewsets.ModelViewSet):
    queryset = FocusZoneVideo.objects.all()
    serializer_class = FocusZoneVideoSerializer
    permission_classes = [IsAuthenticated, IsCoach]
    pagination_class = None
    
    def get_queryset(self):
        queryset = FocusZoneVideo.objects.all()
        
        q_focus_zone = self.request.GET.get('focus_zone', None)
        if q_focus_zone is not None:
            queryset = queryset.filter(Q(focus_zone_video_with_focus_zone_video_library__focus_zone=q_focus_zone))
        
        # q_focus_zone_library = self.request.GET.get('focus_zone_library', None)
        # if q_focus_zone_library is not None:
        #     queryset = queryset.filter(Q(focus_zone_library=q_focus_zone_library))
        
        # q_focus_zone_video = self.request.GET.get('focus_zone_video', None)
        # if q_focus_zone_video is not None:
        #     queryset = queryset.filter(Q(focus_zone_video=q_focus_zone_video))
        
        queryset = queryset.order_by('-created_at').distinct()
        return queryset

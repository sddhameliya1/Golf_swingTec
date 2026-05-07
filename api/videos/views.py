from django.shortcuts import render
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User, Group, Permission
from django.db.models import Q, Prefetch
from collections import OrderedDict
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.pagination import PageNumberPagination
from rest_framework import viewsets
from django.shortcuts import get_object_or_404

from api.models import Category, Video
from .serializers import CategorySerializer, VideoSerializer, CategoryVideoSerializer
from api import status_http
from api.permissions import IsCoach, IsCoachMember
from api.custom_pagination import LibraryCustomPagination
from api.helpers import is_coach, is_member

class CategoryViewSet(viewsets.ModelViewSet):
    # queryset = Category.objects.all()
    queryset = Category.objects.prefetch_related(Prefetch(
        'videos',
        queryset=Video.objects.filter(is_display=True)))
    serializer_classes = {
        'retrieve': CategoryVideoSerializer,
    }
    default_serializer_class = CategorySerializer # Your default serializer
    # permission_classes = [IsAuthenticated]
    permission_classes = []
    pagination_class = None
    lookup_field = 'slug'

    def get_serializer_class(self):
        return self.serializer_classes.get(self.action, self.default_serializer_class)
    
    def list(self, request, *args, **kwargs):
        queryset = Category.objects.all()
        q_search = self.request.GET.get('search')
        if q_search and len(q_search) > 0:
            queryset = queryset.filter(
                Q(name__icontains=q_search) |
                Q(description__icontains=q_search) |
                Q(videos__title__icontains=q_search) |
                Q(videos__description__icontains=q_search)
            )
        serializer_query = CategoryVideoSerializer(queryset, many=True)
        return Response(serializer_query.data, status=status.HTTP_200_OK)   

    def retrieve(self, request, slug=None):
        queryset = Category.objects.prefetch_related(Prefetch(
            'videos',
            queryset=Video.objects.filter(is_display=True).distinct())
        )
        q_search = self.request.GET.get('search')
        if q_search and len(q_search) > 0:
            queryset = Category.objects.prefetch_related(Prefetch(
                    'videos',
                    queryset=Video.objects.filter(
                        Q(is_display=True),
                        (
                            Q(title__icontains=q_search) |
                            Q(description__icontains=q_search)
                        )
                    ).distinct()
                )
            )
        
        datas = get_object_or_404(queryset, slug=slug)
        serializer = CategoryVideoSerializer(datas)
        return Response(serializer.data, status=status.HTTP_200_OK)

class VideoViewSet(viewsets.ModelViewSet):
    queryset = Video.objects.all()
    serializer_class = VideoSerializer
    # permission_classes = [IsAuthenticated]
    permission_classes = []
    lookup_field = 'slug'
    pagination_class = LibraryCustomPagination

    def get_permissions(self):
        if self.action == 'create' or self.action == 'update' or self.action == 'destroy':
            return [IsAuthenticated(), IsCoachMember(),]
        if self.action == 'get_all_video':
            return [IsAuthenticated(), IsCoachMember(),]
        return []

    def get_queryset(self):
        slug = self.kwargs['slug']
        return Video.objects.filter(categories__slug=slug).order_by('-created_at')

    # def get_permissions(self):
    #     if self.action == 'get_all_video':
    #         return [IsAuthenticated(), IsCoachMember(),]
    #     return [IsAuthenticated(),]

    def list(self, request, *args, **kwargs):
        queryset = Video.objects.filter(is_display=True, categories__isnull=False).order_by('-created_at')
        
        q_search = self.request.GET.get('search')
        if q_search and len(q_search) > 0:
            queryset=queryset.filter(
                (
                    Q(title__icontains=q_search) |
                    Q(description__icontains=q_search)
                )
            ).distinct()
            
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    def retrieve(self, request, **kwargs):
        try:
            queryset = Video.objects.get(slug=kwargs['slug'])
            serializer = VideoSerializer(queryset)
            return Response(serializer.data)
        except:
            return Response({'detail': 'Video Not Found'}, status=status.HTTP_404_NOT_FOUND)
    
    def update(self, request, slug, format=None):
        try:
            queryset = Video.objects.get(slug=slug)
            datas = request.data
            serializer = VideoSerializer(queryset, data=datas)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except:
            return Response({'detail': 'Video Not Found'}, status=status.HTTP_404_NOT_FOUND)
    
    def destroy(self, request, slug, format=None):
        try:
            queryset = Video.objects.get(slug=slug)
            queryset.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except:
            return Response({'detail': 'Video Not Found'}, status=status.HTTP_404_NOT_FOUND)

    # get list all lesson ( filter by user_id)
    @action(methods=["GET"], detail=False, url_path="get_all_video", url_name="get_all_video")
    def get_all_video(self, request, *args, **kwargs):
        queryset = Video.objects.filter(Q(is_display=True)).order_by('-updated_at')
        
        # ===== only_me param
        q_only_me = self.request.GET.get('only_me', False)
        q_user_id = self.request.GET.get('user_id', None)

        if q_only_me == 'true' or is_member(request):
            if q_user_id is not None:
                queryset = queryset.filter(Q(created_by__id=q_user_id)) # fitler only user_id params
            else:
                queryset = queryset.filter(Q(created_by=request.user)) # fitler current user
        else:
            if q_user_id is not None:
                queryset = queryset.filter(Q(created_by=None) | Q(created_by__id=q_user_id) | Q(created_by=request.user)) ## filter current user and user_id param
            else:
                queryset = queryset.filter(Q(created_by=None) | Q(created_by=request.user)) # default filter current user and video default
        
        # ===== search param
        q_search = self.request.GET.get('search')
        if q_search and len(q_search) > 0:
            queryset=queryset.filter(
                (
                    Q(title__icontains=q_search) |
                    Q(description__icontains=q_search)
                )
            ).distinct()
        
        q_order_by = self.request.GET.get('order_by')
        if q_order_by and len(q_order_by) > 0:
            queryset=queryset.order_by(q_order_by)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

@api_view(['POST'])
# @permission_classes([IsAuthenticated, IsCoach,])
def upload_video_library(request):
    if request.method == 'POST':
        _upload_file = request.data['upload']
        if _upload_file:
            try:
                library = Video.objects.create(created_by=request.user, path_video=_upload_file, title=_upload_file.name)
                return Response({
                    "fileName": library.path_video.url,
                    "uploaded": 1,
                    "url": library.path_video.url,
                }, status=status.HTTP_201_CREATED)
            except:
                return Response({
                    "detail": {
                        "message": "Video Invalid",
                    },
                    "uploaded": 0,
                    "url": None,
                }, status=status.HTTP_200_OK)
    return Response({'detail': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)  
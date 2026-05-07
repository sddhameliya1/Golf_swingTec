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
from PIL import Image
from taggit.models import Tag

from api.models import LessonCategory, Lesson, ImageLibrary, LessonsOfStudent, ExerciseLibrary, SevenStageSwingCategory, SevenStageSwingLibrary, Video
from api.custom_pagination import LibraryCustomPagination
from .serializers import LessonCategorySerializer, LessonSerializer, ImageLibrarySerializer, \
    ExerciseLibraryListSerializer, ExerciseLibrarySerializer, SevenStageSwingCategorySerializer, \
    SevenStageSwingLibraryListSerializer, SevenStageSwingLibrarySerializer, SevenStageSwingGroupbyCategorySerializer, ExerciseLibraryGroupbyCategorySerializer
from api import status_http
from api.permissions import IsCoach, IsMember, IsCoachMember

# =========================
# SevenStageSwing 
# =========================

class SevenStageSwingViewSet(viewsets.ModelViewSet):
    queryset = SevenStageSwingLibrary.objects.filter(is_display=True).order_by('-created_at')
    serializer_classes = {
        'retrieve': SevenStageSwingLibrarySerializer,
    }
    default_serializer_class = SevenStageSwingLibraryListSerializer # Your default serializer
    permission_classes = [IsAuthenticated, IsCoach]
    lookup_field = 'slug'

    def get_serializer_class(self):
        return self.serializer_classes.get(self.action, self.default_serializer_class)
    
    # get list by category slug
    @action(methods=["GET"], detail=False, url_path="list_by_category_slug", url_name="list_by_category_slug")
    def list_by_category_slug(self, request, *args, **kwargs):
        queryset = SevenStageSwingLibrary.objects.filter(is_display=True, seven_stage_swing_category__slug=kwargs['slug']).order_by('-created_at')

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    # get list all category
    @action(methods=["GET"], detail=False, url_path="list_all_category", url_name="list_all_category")
    def list_all_category(self, request, *args, **kwargs):
        queryset = SevenStageSwingCategory.objects.all().order_by('order')
        serializer_query = SevenStageSwingCategorySerializer(queryset, many=True)
        return Response(serializer_query.data, status=status.HTTP_200_OK)
    
    # get all library by_category
    @action(methods=["GET"], detail=False, url_path="get_all_library_by_category", url_name="get_all_library_by_category")
    def get_all_library_by_category(self, request, *args, **kwargs):
        # SevenStageSwingLibrary
        queryset = SevenStageSwingCategory.objects.all().order_by('order')
        serializer_query = SevenStageSwingGroupbyCategorySerializer(queryset, many=True)

        queryset1 = LessonCategory.objects.all()
        serializer_query1 = ExerciseLibraryGroupbyCategorySerializer(
            queryset1, 
            many=True,
            context={
                'request': request
            }
        )
        results = [
            { # SevenStageSwingLibrary
                'key': 'SevenStageSwingLibrary',
                'name': '7 Stage Program',
                'datas': serializer_query.data
            },
            { # ExerciseLibrary
                'key': 'ExerciseLibrary',
                'name': 'Exercise Library',
                'datas': serializer_query1.data
            }
        ]
        return Response(results, status=status.HTTP_200_OK)   

# =========================
# ExerciseLibrary 
# =========================

class ExerciseLibraryViewSet(viewsets.ModelViewSet):
    serializer_classes = {
        'retrieve': ExerciseLibrarySerializer,
        'create': ExerciseLibrarySerializer,
        'update': ExerciseLibrarySerializer,
    }
    default_serializer_class = ExerciseLibraryListSerializer # Your default serializer
    permission_classes = [IsAuthenticated, IsCoach]
    lookup_field = 'slug'
    pagination_class = LibraryCustomPagination

    def get_queryset(self):
        return ExerciseLibrary.objects.filter(
            Q(is_display=True),
            (
                Q(user=self.request.user) | 
                Q(user__isnull=True) | 
                Q(user__groups__name__in=[settings.GROUP_NAME['ADMIN']]) |
                Q(user__is_staff=True) |
                Q(user__is_superuser=True)
            )
        ).distinct().order_by('-created_at')

    def get_serializer_class(self):
        return self.serializer_classes.get(self.action, self.default_serializer_class)
    
    def retrieve(self, request, slug=None):
        # a = self.get_object()
        query = ExerciseLibrary.objects.filter(slug=slug).first()
        if query:
            serializer = self.get_serializer(query)
            return Response(serializer.data)
        return Response({'error': 'Exercise Library Not Found'}, status=status.HTTP_404_NOT_FOUND)
    
    # get list by category slug
    @action(methods=["GET"], detail=False, url_path="list_by_category_slug", url_name="list_by_category_slug")
    def list_by_category_slug(self, request, *args, **kwargs):
        queryset = ExerciseLibrary.objects.filter(
            Q(is_display=True), 
            Q(lesson_category__slug=kwargs['slug']),
            (
                Q(user=self.request.user) | 
                Q(user__isnull=True) | 
                Q(user__groups__name__in=[settings.GROUP_NAME['ADMIN']]) |
                Q(user__is_staff=True) |
                Q(user__is_superuser=True)
            )
        ).distinct().order_by('-created_at')

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)


# =========================
# Lesson
# =========================

class LessonCategoryViewSet(viewsets.ModelViewSet):
    queryset = LessonCategory.objects.all().order_by('id')
    serializer_class = LessonCategorySerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

class LessonViewSet(viewsets.ModelViewSet):
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated, IsCoachMember, IsMember]
    lookup_field = 'slug'
    queryset = Lesson.objects.order_by('-created_at')

    # def get_queryset(self):
    #     return Lesson.objects.filter(user_id=self.request.user).order_by('-created_at')

    def get_permissions(self):
        if self.action == 'get_all_lesson':
            return [IsAuthenticated(), IsMember(),]
        return [IsAuthenticated(), IsCoachMember(),]

    def list(self, request, *args, **kwargs):
        # queryset = Lesson.objects.filter(user_id=self.request.user).order_by('-created_at')
        query_filter = Q(user_id=self.request.user)
        # q_search = self.request.GET.get('search')
        # if q_search and len(q_search) > 0:
        #     query_filter.add(Q(title__icontains=q_search), Q.OR)
        #     query_filter.add(Q(subtitle__icontains=q_search), Q.OR)
        #     query_filter.add(Q(body__icontains=q_search), Q.OR)
        q_only_me = self.request.GET.get('only_me', False)
        if q_only_me:
            if q_only_me == 'true':
                query_filter.add(Q(students_of_coaches=None), Q.AND)
            elif q_only_me == 'false':
                query_filter.add(Q(students_of_coaches__member=self.request.user), Q.OR)

        queryset = Lesson.objects.filter(query_filter).order_by('-created_at')

        # Search
        q_search = self.request.GET.get('search')
        if q_search and len(q_search) > 0:
            queryset = queryset.filter(
                Q(title__icontains=q_search) |
                Q(subtitle__icontains=q_search) |
                Q(body__icontains=q_search)
            )



        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    def retrieve(self, request, **kwargs):
        try:
            queryset = Lesson.objects.get(slug=kwargs['slug'])
            serializer = LessonSerializer(queryset)
            return Response(serializer.data)
        except:
            return Response({'detail': 'Lesson Not Found'}, status=status.HTTP_404_NOT_FOUND)

    # get list all lesson ( filter by user_id)
    @action(methods=["GET"], detail=False, url_path="get_all_lesson", url_name="get_all_lesson")
    def get_all_lesson(self, request, *args, **kwargs):
        queryset = Lesson.objects.filter(is_display=True).order_by('-created_at')
        
        user_id = request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    # get list post lesson
    @action(methods=["GET"], detail=False, url_path="get_lesson_post", url_name="get_lesson_post")
    def get_lesson_post(self, request, *args, **kwargs):
        queryset = Lesson.objects.filter(Q(is_display=True), (Q(user_id=self.request.user) | Q(students_of_coaches__member=self.request.user))).order_by('-created_at').distinct()
        user_id = request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if 'slug' in kwargs:
            queryset = queryset.filter(lesson_category_id__slug=kwargs['slug'])

        q_search = self.request.GET.get('search')
        if q_search and len(q_search) > 0:
            queryset = queryset.filter(
                Q(title__icontains=q_search) |
                Q(subtitle__icontains=q_search) |
                Q(body__icontains=q_search)
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    # get tags
    @action(methods=["GET"], detail=False, url_path="get_tags", url_name="get_tags")
    def get_tags(self, request, *args, **kwargs):
        tags = Tag.objects.all().values()
        return Response(list(tags), status=status.HTTP_200_OK)   


class ImageLibraryViewSet(viewsets.ModelViewSet):
    serializer_class = ImageLibrarySerializer
    permission_classes = [IsAuthenticated, IsCoachMember]
    pagination_class = LibraryCustomPagination

    def get_permissions(self):
        return [IsAuthenticated(), IsCoachMember(),]

    def get_queryset(self):
        current_user = self.request.user
        queryset = ImageLibrary.objects.all().exclude(image="").order_by('-id')

        # ===== only_me param
        q_only_me = self.request.GET.get('only_me', False)
        q_user_id = self.request.GET.get('user_id', None)
        if q_only_me == 'true':
            if q_user_id is not None:
                queryset = queryset.filter(Q(user_id__id=q_user_id)) # fitler only user_id params
            else:
                queryset = queryset.filter(Q(user_id=current_user)) # fitler current user
        else:
            if q_user_id is not None:
                queryset = queryset.filter(Q(user_id__id=q_user_id) | Q(user_id=current_user)) ## filter current user and user_id param
            else:
                queryset = queryset.filter(Q(user_id=current_user)) # default filter current user

        # ===== search param
        q_search = self.request.GET.get('search')
        if q_search and len(q_search) > 0:
            queryset=queryset.filter(
                (
                    Q(title__icontains=q_search)
                )
            ).distinct()
        return queryset
    
    def retrieve(self, request, **kwargs):
        try:
            queryset = ImageLibrary.objects.get(id=kwargs['pk'])
            serializer = ImageLibrarySerializer(queryset)
            return Response(serializer.data)
        except:
            return Response({'detail': 'Image Not Found'}, status=status.HTTP_404_NOT_FOUND)

    def update(self, request, pk, format=None):
        try:
            queryset = ImageLibrary.objects.get(id=pk)
            datas = request.data
            serializer = ImageLibrarySerializer(queryset, data=datas)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except:
            return Response({'detail': 'Image Not Found'}, status=status.HTTP_404_NOT_FOUND)

    def destroy(self, request, pk, format=None):
        try:
            queryset = ImageLibrary.objects.get(id=pk)
            queryset.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except:
            return Response({'detail': 'Image Not Found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
# @permission_classes([IsAuthenticated, IsCoach,])
def upload_image_library(request):
    if request.method == 'POST':

        if request.data['upload']:
            try:
                Image.open(request.data['upload'])
                imageLibrary = ImageLibrary.objects.create(user_id=request.user, image=request.data['upload'])
                return Response({
                    "fileName": imageLibrary.image.url,
                    "uploaded": 1,
                    "url": imageLibrary.image.url,
                }, status=status.HTTP_201_CREATED)
            except:
                return Response({
                    "detail": {
                        "message": "Image Invalid",
                    },
                    "uploaded": 0,
                    "url": None,
                }, status=status.HTTP_200_OK)
    return Response({'detail': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)  



#===========================================================================================

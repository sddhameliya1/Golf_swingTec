
from django.conf.urls import url, include
from django.urls import path

from rest_framework import permissions

from .views import LessonCategoryViewSet, LessonViewSet, ImageLibraryViewSet, upload_image_library, ExerciseLibraryViewSet, SevenStageSwingViewSet

# ===== Category list all
lesson_category_list = LessonCategoryViewSet.as_view({
    'get': 'list', # Get lists
})


# ========== Lesson
# list - create
lesson_list = LessonViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
# get all lesson
lesson_get_all = LessonViewSet.as_view({
    'get': 'get_all_lesson'
})
# get lesson post
lesson_get_post = LessonViewSet.as_view({
    'get': 'get_lesson_post'
})
# detail - update - delete
lesson_detail = LessonViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    # 'patch': 'partial_update',
    'delete': 'destroy'
})

# get tags
lesson_get_tags = LessonViewSet.as_view({
    'get': 'get_tags'
})


# ========== ImageLibrary
# list - create
ImageLibrary_list = ImageLibraryViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
# detail - update - delete
ImageLibrary_detail = ImageLibraryViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    # 'patch': 'partial_update',
    'delete': 'destroy'
})



# ========== ExerciseLibrary
# list - create
exerciseLibrary_list = ExerciseLibraryViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
# detail - update - delete
exerciseLibrary_detail = ExerciseLibraryViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    'delete': 'destroy',
})
# get lesson get
exerciseLibrary_list_by_category_slug = ExerciseLibraryViewSet.as_view({
    'get': 'list_by_category_slug'
})

# ========== SevenStageSwing
# list - create
sevenStageSwing_list = SevenStageSwingViewSet.as_view({
    'get': 'list',
})
# detail - update - delete
sevenStageSwing_detail = SevenStageSwingViewSet.as_view({
    'get': 'retrieve',
})
# get lesson get
sevenStageSwing_list_by_category_slug = SevenStageSwingViewSet.as_view({
    'get': 'list_by_category_slug'
})
# get lesson get
sevenStageSwing_list_all_category = SevenStageSwingViewSet.as_view({
    'get': 'list_all_category'
})


# get all library by category
get_all_library_by_category = SevenStageSwingViewSet.as_view({
    'get': 'get_all_library_by_category'
})

# ======================== 
urlpatterns = [
    # ========== Lesson
    path('lesson/categories/', lesson_category_list),
    path('lesson/', lesson_list, name='lesson_list'),
    path('lesson/get-post/', lesson_get_post, name = 'lesson_get_post'),
    path('lesson/get-tags/', lesson_get_tags, name = 'lesson_get_tags'),
    path('lesson/get-post/<slug:slug>/', lesson_get_post, name = 'lesson_get_post'),
    path('lesson/get-all/', lesson_get_all, name = 'lesson_get_all'),
    path('lesson/<slug:slug>/', lesson_detail, name = 'lesson_detail_slug'),

    # ========== Image Library
    path('image-library/', ImageLibrary_list, name = 'ImageLibrary_list'),
    path('image-library/<int:pk>/', ImageLibrary_detail, name = 'ImageLibrary_detail'),

    path('image-library/ck-editor-upload/', upload_image_library),
    
    # ========== Exercise Library
    path('exercise-library/', exerciseLibrary_list, name = 'exerciseLibrary_list'),
    path('exercise-library/category/<slug:slug>/', exerciseLibrary_list_by_category_slug, name = 'exerciseLibrary_list_by_category_slug'),
    path('exercise-library/<slug:slug>/', exerciseLibrary_detail, name = 'exerciseLibrary_detail'),

    # ========== SevenStageSwing
    path('seven-stage-swing-library/', sevenStageSwing_list, name = 'sevenStageSwing_list'),
    path('seven-stage-swing-library/get-all-category/', sevenStageSwing_list_all_category, name = 'sevenStageSwing_list_all_category'),
    path('seven-stage-swing-library/category/<slug:slug>/', sevenStageSwing_list_by_category_slug, name = 'sevenStageSwing_list_by_category_slug'),
    path('seven-stage-swing-library/<slug:slug>/', sevenStageSwing_detail, name = 'sevenStageSwing_detail'),

    path('get-all-library-by-category/', get_all_library_by_category, name = 'get_all_library_by_category'),

]
from django.conf.urls import url, handler404
from django.urls import path
from django.contrib.auth import views as auth_views
from .views import *
from django.views.generic.base import RedirectView
urlpatterns = [
    # path('', RedirectView.as_view(url='admin/')),
    path('admin/', Index, name="Index"),
    path('login/', login_view, name="login"),
    path('logout/', logout_view, name='logout'),
    path('change-password/', change_password_view, name='change-password'),
    path('update-profile/', update_profile_view, name='update-profile'),
    #
    path('list-user/', list_user_view, name='list-user'),
    path('<int:id>/profile-user/', profile_user_view, name='profile-user'),
    path('<int:id>/delete-user/', delete_user_view, name='delete-user'),
    path('search-user/', search_user_view, name='search-user'),
    path('filter-user/', filter_user_view, name='filter-user'),
    # Call popup
    url(r'^call-list-student-popup/$', call_list_student_popup, name='call_list_student_popup'),
    #
    path('list-practice-membership/', list_practice_membership_view, name='list-practice-membership'),
    path('<int:id>/update-practice-membership/', update_practice_membership_view, name='update-practice-membership'),
    path('add-practice-membership/', add_practice_membership_view, name='add-practice-membership'),
    path('<int:id>/delete-practice-membership/', delete_practice_membership_view, name='delete-practice-membership'),
    #
    path('list-lesson-membership/', list_lesson_membership_view, name='list-lesson-membership'),
    path('<int:id>/update-lesson-membership/', update_lesson_membership_view, name='update-lesson-membership'),
    path('add-lesson-membership/', add_lesson_membership_view, name='add-lesson-membership'),
    path('<int:id>/delete-lesson-membership/', delete_lesson_membership_view, name='delete-lesson-membership'),
    #
    path('list-payment/', list_payment_log_view, name='list-payment'),
    path('<int:id>/detail-payment/', detail_payment_log_view, name='detail-payment'),
    path('search-payment/', search_payment_log_view, name='search-payment'),
    path('export-payment/', export_payment_log_view, name='export_payment_log_view'),
    #
    path('list-category-video/', list_category_view, name='list-category-video'),
    path('add-category-video/', add_category_view, name='add-category-video'),
    path('<int:id>/update-category-video/', update_category_view, name='update-category-video'),
    path('<int:id>/delete-category-video/', delete_category_view, name='delete-category-video'),
    path('search-category-video/', search_category_view, name='search-category-video'),
    #
    path('list-video/', list_video_view, name='list-video'),
    path('ckeditor-list-video/', list_video_ckeditor_view),
    path('add-video/', add_video_view, name='add-video'),
    path('<int:id>/update-video/', update_video_view, name='update-video'),
    path('<int:id>/delete-video/', delete_video_view, name='delete-video'),
    path('search-video/', search_video_view, name='search-video'),
    #
    path('list-images-library/', list_images_library_view, name='list-images-library'),
    path('add-images-library/', add_images_library_view, name='add-images-library'),
    path('<int:id>/update-images-library/', update_images_library_view, name='update-images-library'),
    path('<int:id>/delete-images-library/', delete_images_library_view, name='delete-images-library'),
    # Call popup
    url(r'^call-image-popup/$', call_image_popup, name='call_image_popup'),
    #
    path('list-lesson/', list_lesson_view, name='list-lesson'),
    path('<int:id>/update-lesson/', update_lesson_view, name='update-lesson'),
    path('add-lesson/', add_lesson_view, name='add-lesson'),
    path('<int:id>/delete-lesson/', delete_lesson_view, name='delete-lesson'),
    path('search-lesson/', search_lesson_view, name='search-lesson'),
    #
    path('list-exercise/', list_exercise_library_view, name='list-exercise'),
    path('add-exercise/', add_exercise_library_view, name='add-exercise'),
    path('<int:id>/update-exercise/', update_exercise_library_view, name='update-exercise'),
    path('<int:id>/delete-exercise/', delete_exercise_library_view, name='delete-exercise'),
    #
    path('list-stage-swing/', list_seven_stage_swing_library_view, name='list-stage-swing'),
    path('add-stage-swing/', add_seven_stage_swing_library_view, name='add-stage-swing'),
    path('<int:id>/update-stage-swing/', update_seven_stage_swing_library_view, name='update-stage-swing'),
    path('<int:id>/delete-stage-swing/', deleter_seven_stage_swing_library_view, name='delete-stage-swing'),
    # laulv
    path('video-course-list-payment-log/', video_course_list_payment_log_view, name='video_course_list_payment_log_view'),
    path('video-course-search-payment/', video_course_search_payment_log_view, name='video-course-search-payment'),
    path('<int:id>/video-course-detail-payment/', video_course_detail_payment_log_view, name='video-course-detail-payment'),
    path('video-course-list-all/', video_course_list_all_view, name='video_course_list_all_view'),
    # laulv end
    path('ckeditor-list-video-course/', list_video_course_ckeditor_view),
    path('add-video-course/', add_video_course_view, name='add-video-course'),
    path('<int:id>/update-video-course/', update_video_course_view, name='update-video-course'),
    path('<int:id>/delete-video-course/', delete_video_course_view, name='delete-video-course'),
    path('search-video-course/', search_video_course_view, name='search-video-course'),
    path('list-user-1/', list_user_view_1, name='list-user-1'),
]

handler404 = 'management.views.handle_404_view'
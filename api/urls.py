
from django.conf.urls import url, include
from django.urls import path

from rest_framework import permissions

from .serializers import MySimpleJWTSerializer, MyTokenObtainPairView
from .views import change_password_view, update_user_profile_view, get_profile_view, registration_view, \
                    forgot_password_view, resend_link_activation_view, active_account_view, create_access_token_view, \
                        reset_password_view, get_country_view, dashboard_view, get_invite_info_view
                        

urlpatterns = [
    path('get-country-list/', get_country_view),

    path('get-user-dashboard/', dashboard_view),

    # user
    # path('account/get-group-with-permission/', get_group_with_permission_view),
    path('account/get-user-profile/', get_profile_view),
    path('account/update-user-profile/', update_user_profile_view),
    path('account/change-password/', change_password_view),
    # auth
    url(r'^auth/login/$', MyTokenObtainPairView.as_view()),
    path('auth/register/', registration_view),    
    path('auth/register/get-invite-info/', get_invite_info_view),    
    path('auth/forgot-password/', forgot_password_view),
    path('auth/resend-link-active/', resend_link_activation_view),
    path('auth/active-account/', active_account_view),
    path('auth/create-access-token/', create_access_token_view),
    path('auth/reset-password/', reset_password_view),

    path('payments/', include('api.payments.urls')), # Payment
    path('payments-course/', include('api.payment_course.urls')), # Payment Course
    path('', include('api.videos.urls')), # Video - Category
    path('', include('api.lessons.urls')), # Lessons
    path('', include('api.students_of_coach.urls')), # StudentsOfCoach
    path('', include('api.video_course.urls')), # Video - Category - Course
    path('', include('api.golf_swings.urls')), # Golf Swings
    path('stripe/', include('api.stripe.urls')), # stripe
    path('', include('api.reports.urls')), # reports
    path('focus-zone/', include('api.focus_zone.urls')), # focus zone
    path('chat/', include('api.chat.urls')), # focus zone
]
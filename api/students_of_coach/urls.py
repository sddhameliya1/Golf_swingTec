
from django.conf.urls import url, include
from django.urls import path

from rest_framework import permissions

from .views import StudentsOfCoachViewSet, LessonsOfStudentViewSet

# ========== StudentsOfCoach
# list - create
students_of_coach = StudentsOfCoachViewSet.as_view({
    'get': 'list',
    'post': 'create'
})

students_of_coach_detail = StudentsOfCoachViewSet.as_view({
    'get': 'retrieve', # Get detail by id
    'put': 'update', # Update by id
    'delete': 'destroy'
})

# get filter members
students_of_coach_filter_members = StudentsOfCoachViewSet.as_view({
    'get': 'filter_members'  # params (email)
})

# get list all lesson of members
students_of_coach_list_lesson_of_members = StudentsOfCoachViewSet.as_view({
    'get': 'list_lesson_of_members'
})

# send invite
students_of_coach_send_invite = StudentsOfCoachViewSet.as_view({
    'post': 'send_invite'
})

# re send invite
students_of_coach_re_send_invite = StudentsOfCoachViewSet.as_view({
    'post': 're_send_invite'
})

# get all student
students_of_coach_get_all_member = StudentsOfCoachViewSet.as_view({
    'get': 'get_all_member'
})

# set member free
students_of_coach_free = StudentsOfCoachViewSet.as_view({
    # 'get': 'list',
    'post': 'set_member_free'
})

# get all students
students_of_coach_get_all_students = StudentsOfCoachViewSet.as_view({
    'get': 'get_all_students',
})

# get all students
students_of_coach_get_all_coachs = StudentsOfCoachViewSet.as_view({
    'get': 'get_all_coachs',
})

students_of_coach_get_coach = StudentsOfCoachViewSet.as_view({
    'get': 'get_coach',
})

# switch user type
students_of_coach_update_student = StudentsOfCoachViewSet.as_view({
    # 'get': 'list',
    'post': 'update_student'
})

# get filter student
students_of_coach_filter_students = StudentsOfCoachViewSet.as_view({
    'get': 'filter_students'  
})

# get filter student not pagination
filter_students_not_pagination = StudentsOfCoachViewSet.as_view({
    'get': 'filter_students_not_pagination'  
})

# ========== LessonsOfStudent
# list - create
lessons_of_student = LessonsOfStudentViewSet.as_view({
    # 'get': 'list',
    'post': 'create'
})

lessons_of_student_detail = LessonsOfStudentViewSet.as_view({
    'get': 'retrieve',
    'put': 'update', # Update by id
    'delete': 'destroy'
})

# ======================== 
urlpatterns = [
    # ========== StudentsOfCoach
    path('students-of-coach/', students_of_coach, name='students_of_coach'),
    path('students-of-coach/list-all-lesson-of-member/<int:pk>/', students_of_coach_list_lesson_of_members, name='students_of_coach_list_lesson_of_members'),
    path('students-of-coach/members-filter/', students_of_coach_filter_members, name='students_of_coach_filter_members'),
    path('students-of-coach/send-invite/', students_of_coach_send_invite, name='students_of_coach_send_invite'),
    path('students-of-coach/re-send-invite/', students_of_coach_re_send_invite, name='students_of_coach_re_send_invite'),
    path('students-of-coach/get-all/', students_of_coach_get_all_member, name='students_of_coach_get_all_member'),
    path('students-of-coach/get-all-students/', students_of_coach_get_all_students, name='students_of_coach_get_all_students'),
    path('students-of-coach/get-all-coachs/', students_of_coach_get_all_coachs, name='students_of_coach_get_all_coachs'),
    path('students-of-coach/get-coach/', students_of_coach_get_coach, name='students_of_coach_get_coach'),
    path('students-of-coach/set-member-free/', students_of_coach_free, name='students_of_coach_free'),
    path('students-of-coach/update-student/', students_of_coach_update_student, name='students_of_coach_update_student'),
    path('students-of-coach/<int:pk>/', students_of_coach_detail, name='students_of_coach_detail'),
    # 
    path('students-of-coach/students-filter/', students_of_coach_filter_students, name='students_of_coach_filter_students'),
    path('students-of-coach/students-filter-not-pagination/', filter_students_not_pagination, name='filter_students_not_pagination'),

    # ========== LessonsOfStudent
    path('lessons-of-student/', lessons_of_student, name='lessons_of_student'),
    path('lessons-of-student/<int:pk>/', lessons_of_student_detail, name='lessons_of_student_detail'),
]
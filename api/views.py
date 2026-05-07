from django.utils.timezone import now
from django.shortcuts import render
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User, Group, Permission
from django.db.models import Q
from .models import Country, StudentsOfCoach, Lesson, ExerciseLibrary, SevenStageSwingLibrary, \
                        ImageLibrary, Video, PaymentLogVideoCourse, Profile, LessonsOfStudent
from golf_swings.models import GolfSwingToken, GolfSwingPaymentLog, GolfSwing, GolfSwingPaymentItem
from api.golf_swings.serializers import GolfSwingPaymentLogSerializer
from collections import OrderedDict
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import ChangePasswordSerializer, UpdateProfileSerializer, RegistrationSerializer, ForgotPasswordSerializer, \
                        ResendActivationLinkSerializer, ActiveAccountSerializer, CreateAccessTokenSerializer, \
                            ResetPasswordSerializer, GroupSerializer, CountrySerializer, ProfileSerializer

from api.lessons.serializers import LessonListSerializer
from api.payment_course.serializers import PaymentLogVideoCourseSimpleSerializer
from api.chat.services.chat_thread_service import ChatThreadService

from . import status_http
from .helpers import is_member
from lib import stripe

@api_view(['GET'])
@permission_classes([IsAuthenticated, ])
def dashboard_view(request):
    if request.method == 'GET':
        currentUser = request.user
        myRole = None
        studentsOfCoachFilter = None
        if currentUser.groups.filter(name=settings.GROUP_NAME['MEMBER']).exists():
            myRole = settings.GROUP_NAME['MEMBER']
            studentsOfCoachFilter = {'member': currentUser}
        if currentUser.groups.filter(name=settings.GROUP_NAME['COACH']).exists():
            myRole = settings.GROUP_NAME['COACH']
            studentsOfCoachFilter = {'coach': currentUser}

        if myRole is None:
            return Response({'detail': 'Current User No Role'}, status=status.HTTP_400_BAD_REQUEST)
        
        # count student of coach if current user role is COACH, or count coach of member if current user role is MEMBER
        studentsOfCoachCount = StudentsOfCoach.objects.filter(**studentsOfCoachFilter).distinct().count()

        # count my lesson
        lessonCount = Lesson.objects.filter(user_id=currentUser).count()

        # get my leson 10 item
        myLessons = Lesson.objects.filter(user_id=currentUser)[:10]

        
        # count ImageLibrary
        imageLibraryCount = ImageLibrary.objects.filter(user_id=currentUser).count()
        
        coachData = {}
        if myRole == settings.GROUP_NAME['COACH']:
            # count ExerciseLibrary
            exerciseLibraryCount = ExerciseLibrary.objects.filter(user_id=currentUser).count()

            # count SevenStageSwingLibrary
            sevenStageSwingLibraryCount = SevenStageSwingLibrary.objects.count()

            # count Video
            videoCount = Video.objects.count()


            # response data
            coachData = {
                'exerciseLibraryCount': exerciseLibraryCount,
                'sevenStageSwingLibraryCount': sevenStageSwingLibraryCount,
                'videoCount': videoCount,
            }

        # response data
        data = {
            'studentsOfCoachCount': studentsOfCoachCount,
            'lessonCount': lessonCount,
            'imageLibraryCount': imageLibraryCount,
            'myLessons': LessonListSerializer(myLessons, many=True).data
        }

        data.update(coachData)

        return Response(data, status=status.HTTP_200_OK)            
    return Response({'detail': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def get_country_view(request):
    if request.method == 'GET':
        country_list = Country.objects.all()
        serializer_country_list = CountrySerializer(country_list, many=True)
        return Response(serializer_country_list.data, status=status.HTTP_200_OK)            
    return Response({'detail': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)  

@api_view(['GET'])
def get_invite_info_view(request, ):
    if request.method == 'GET':
        try:
            students_of_coach = StudentsOfCoach.objects.filter(coach__email=request.GET['inviteBy'],member__email=request.GET['inviteEmail']).first()
            return Response({
                'first_name': students_of_coach.member.first_name,
                'last_name': students_of_coach.member.last_name,
            }, status=status.HTTP_200_OK)            
        except:
            return Response({'detail': 'Invitation has expired or you have already used it'}, status=status.HTTP_400_BAD_REQUEST)  

# User ==========================================================

# @api_view(['GET'])
# def get_group_with_permission_view(request):
#     if request.method == 'GET':
#         groups = Group.objects.all()
#         serializer = GroupSerializer(groups, many=True)
#         return Response(serializer.data, status=status.HTTP_200_OK)            
#     return Response({'detail': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST) 


@api_view(['GET'])
@permission_classes([IsAuthenticated, ])
def get_profile_view(request):
    if request.method == 'GET':
        current_user = request.user
        data = {}        
        data['email'] = current_user.email
        user = User.objects.get(email=current_user.email)
        data['first_name'] = user.first_name
        data['last_name'] = user.last_name
        data['id'] = user.id
        groups = Group.objects.filter(user=current_user).all()
        groups_ = []
        for g in groups:
            groups_.append(g.name) ## += g.name + ';'
        data['groups'] = groups_   
        # 
        permissions = Permission.objects.filter(Q(user=user) | Q(group__user=user)).all()
        permissions_user = []
        for p in permissions:            
            permissions_user.append(p.name)
        data['permissions'] = permissions_user
        # 
        # groups_all = Group.objects.all()
        # serializer_group_all = GroupSerializer(groups_all, many=True)
        # data['groups_with_permissions'] = serializer_group_all.data
        # 
        profile = {}
        try:
            profile = ProfileSerializer(user.profile).data
        except:
            pass
        data['profile'] = profile
        # 
        data['video_course_is_paid'] = False
        payment = PaymentLogVideoCourse.objects.filter(user_id=current_user, video_course_price__isnull=False, category_course__isnull=True).order_by('created_at')
        if len(payment) > 0:
            data['video_course_is_paid'] = payment.last().paid 
        video_course_payment_log_all = {}
        try:
            payment = PaymentLogVideoCourse.objects.filter(user_id=current_user).order_by('created_at')
            video_course_payment_log_all = PaymentLogVideoCourseSimpleSerializer(payment, many=True).data
        except Exception as error:
            print("get_profile_view: ", str(error))
            pass
        data['video_course_payment_log_all'] = video_course_payment_log_all        
        # swing history
        golf_swing_payment_log = GolfSwingPaymentLog.get_membership_logs(current_user)
        golf_swing_payment_log = golf_swing_payment_log.filter(Q(ended_at__isnull=True)).first()
        data['membership_token_log'] = None
        if golf_swing_payment_log:
            data['membership_token_log'] = GolfSwingPaymentLogSerializer(golf_swing_payment_log).data
        
        # check first time payment 
        golf_swing_payment_log_count = GolfSwingPaymentLog.get_membership_logs(current_user).count()
        data['membership_first_time'] = is_member(request) and golf_swing_payment_log_count == 0
        
        data['lessons_count'] = LessonsOfStudent.objects.filter(students_of_coach__member=current_user).count()
        swings_count = GolfSwing.objects.filter(user_id=current_user)
        data['swings_count'] = swings_count.count()
        data['pending_swings_count'] = swings_count.filter(status=GolfSwing.SUBMITTED_TYPE).count()
        
        # check is DEMO account
        data['is_demo_account'] = is_member(request) and GolfSwingToken.is_demo_account(current_user) > 0

        payment_methods = []
        stripe_customer = {}
        stripe_customer_id = current_user.profile.stripe_customer_id
        if stripe_customer_id is not None:
            try:
                payment_methods = stripe.list_customer_payment_methods(stripe_customer_id)
            except:
                pass
            try:
                stripe_customer = stripe.detail_customer(stripe_customer_id)
            except:
                pass
        data['payment_methods'] = payment_methods
        data['stripe_customer'] = stripe_customer
        
        data['payment_items'] = GolfSwingPaymentItem.objects.all().values('id', 'name', 'type', 'price')
        
        # Get ChatThread uuid for student user
        data['chat_thread_id'] = None
        data['unread_message'] = None
        chat_thread_service = ChatThreadService()
        if settings.GROUP_NAME['MEMBER'] in groups_:
            chat_thread = chat_thread_service.get_chat_thread_by_user(current_user)
            data['chat_thread_id'] = chat_thread.uuid
            data["unread_message"] = chat_thread_service.count_unread_message(chat_thread, request.user)
            print(data["unread_message"])
        elif settings.GROUP_NAME['COACH'] in groups_:
            data['chat_thread_id'] = chat_thread_service.get_most_recent_chat(current_user).uuid

        return Response(data, status=status.HTTP_200_OK)            
    return Response({'detail': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)  


@api_view(['POST'])
@permission_classes([IsAuthenticated, ])
def update_user_profile_view(request):
    if request.method == 'POST':
        # update current user by email
        # request.data['email'] = request.user.email
        serializer = UpdateProfileSerializer(data=request.data, context={
            'request': request
        })
        data = {}
        if serializer.is_valid():
            try:
                if serializer.is_email_exist():
                    data['message'] = 'Email exist!'
                    return Response(data, status=status_http.HTTP_ME_450_EMAIL_EXIST) 
                serializer.save()
                data['email'] = request.data['email']
                data['message'] = 'Update profile successfully'
                return Response(data, status=status.HTTP_200_OK)
            except:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST) 


@api_view(['POST'])
@permission_classes([IsAuthenticated, ])
def change_password_view(request):
    if request.method == 'POST':
        serializer = ChangePasswordSerializer(data=request.data)
        data = {}
        if serializer.is_valid():
            try:
                if not serializer.old_password_validate():
                    data['email'] = request.data['email']
                    data['message'] = 'Old password is incorrect'
                    return Response(data, status=status_http.HTTP_ME_454_OLD_PASSWORD_IS_INCORRECT)
                serializer.update()
                data['email'] = request.data['email']
                data['message'] = 'Change password successfully'
                return Response(data, status=status.HTTP_200_OK)
            except:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)    

# Authentication ==========================================================

@api_view(['POST', 'GET'])
def reset_password_view(request):
    if request.method == 'POST':
        serializer = ResetPasswordSerializer(data=request.data)
        data = {}
        if serializer.is_valid():
            if not serializer.is_token_valid():
                data['message'] = 'Token is incorrect or expired or the email does not exist!'
                return Response(data, status=status_http.HTTP_ME_455_TOKEN_INCORRECT_OR_EXPIRED) 
            user = serializer.change_password()
            data['email'] = user.email
            data['message'] = 'Reset password successfully!'
            return Response(data, status=status.HTTP_200_OK)
        else:
            data['message'] = 'Token has expired'
            return Response(data, status=status.HTTP_400_BAD_REQUEST) 
    
    if request.method == 'GET':
        access_token = request.GET.get('access_token', None)
        if access_token is not None:
            data = {}
            try:
                Profile.objects.get(forgot_password_token=access_token)
                data['status'] = True
            except Profile.DoesNotExist:
                data['status'] = False
        return Response(data, status=status.HTTP_200_OK) 


@api_view(['POST'])
def create_access_token_view(request):
    if request.method == 'POST':
        serializer = CreateAccessTokenSerializer(data=request.data)
        data = {}        
        if serializer.is_valid():
            if not serializer.is_email_exist():
                data['message'] = 'Email does not exist!'
                return Response(data, status=status_http.HTTP_ME_451_EMAIL_DOES_NOT_EXIST) 
            # if serializer.is_account_active():
            #     data['message'] = 'The account is activated. Please login!'
            #     return Response(data, status=status_http.HTTP_ME_452_ACCOUNT_IS_NOT_ACTIVATED)  
            refresh = RefreshToken.for_user(serializer.get_user())
            access_token = str(refresh.access_token)       
            data['access_token'] = access_token                
            return Response(data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def active_account_view(request):
    if request.method == 'POST':
        serializer = ActiveAccountSerializer(data=request.data)
        data = {}
        # access_token = request.headers['x-access-token']
        access_token = request.data['access_token']
        if serializer.is_valid():
            if not serializer.is_email_exist():
                data['message'] = 'Email does not exist!'
                return Response(data, status=status_http.HTTP_ME_451_EMAIL_DOES_NOT_EXIST) 
            if serializer.is_account_active():
                data['message'] = 'The account is activated already. Please login!'
                return Response(data, status=status_http.HTTP_ME_453_ACCOUNT_IS_ACTIVATED)
            if not serializer.is_token_valid(access_token):
                data['message'] = 'Token is incorrect or expired!'
                return Response(data, status=status_http.HTTP_ME_455_TOKEN_INCORRECT_OR_EXPIRED) 
            serializer.save()
            data['email'] = request.data['email']
            data['message'] = 'Activate account successfully!'
            return Response(data, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def resend_link_activation_view(request):
    if request.method == 'POST':
        serializer = ResendActivationLinkSerializer(data=request.data)
        data = {}        
        if serializer.is_valid():
            if not serializer.is_email_exist():
                data['message'] = 'Email does not exist!'
                return Response(data, status=status_http.HTTP_ME_451_EMAIL_DOES_NOT_EXIST) 
            if serializer.is_account_active():
                data['message'] = 'The account is activated already. Please login!'
                return Response(data, status=status_http.HTTP_ME_453_ACCOUNT_IS_ACTIVATED)     
            if serializer.send_mail():
                data['message'] = 'Send an activation link to your email successfully!'                
                return Response(data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def forgot_password_view(request):
    if request.method == 'POST':
        serializer = ForgotPasswordSerializer(data=request.data)
        data = {}        
        if serializer.is_valid():
            # active account if disable
            serializer.active_account()
            
            if not serializer.is_email_exist():
                data['message'] = 'Email does not exist!'
                return Response(data, status=status_http.HTTP_ME_451_EMAIL_DOES_NOT_EXIST) 
            # if not serializer.is_account_active():
            #     data['message'] = 'The account is not activated. Please active it!'
            #     return Response(data, status=status_http.HTTP_ME_452_ACCOUNT_IS_NOT_ACTIVATED)     
            if serializer.send_mail():
                data['message'] = 'Send an activation link to your email successfully!'                
                return Response(data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    else:
        return Response({}, status=status.HTTP_405_METHOD_NOT_ALLOWED)


@api_view(['POST'])
def registration_view(request):
    if request.method == 'POST':
        serializer = RegistrationSerializer(data=request.data)
        data = {}        
        if serializer.is_valid():
            check_exist = serializer.is_email_exist()
            if check_exist:
                data['message'] = check_exist
                return Response(data, status=status_http.HTTP_ME_450_EMAIL_EXIST) 
            user = serializer.save()
            # data['message'] = 'Registered successfully! A mail sent to your mailbox for activation account.'
            data['message'] = 'Registered successfully!'
            data['email'] = user.email
            return Response(data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
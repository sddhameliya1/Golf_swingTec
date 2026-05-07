from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User, Group
from django.db.models import Q
from rest_framework import viewsets

import re

from api.models import StudentsOfCoach, LessonsOfStudent, Profile
from .serializers import StudentsOfCoachSerializer, UserSerializer, LessonsOfStudentSerializer, AllStudentSerializer, UserSerializer
from api.serializers import ProfileSerializer
from api.permissions import IsCoach
from api.zapply_lib import send_email_via_zapply, create_profile_via_zapply, find_leads_by_email_json
from api.helpers import search_filtered_query

# =========================
# StudentsOfCoach 
# =========================

class StudentsOfCoachViewSet(viewsets.ModelViewSet):
    serializer_class = StudentsOfCoachSerializer
    permission_classes = [IsCoach]

    def get_queryset(self):
        
        q_get_all_students = self.request.GET.get('get_all_students', False)
        if q_get_all_students == 'true':
            queryset = StudentsOfCoach.objects.all()
        else:
            queryset = StudentsOfCoach.objects.filter(coach=self.request.user)
        
        q_search = self.request.GET.get('search', '')
        if len(q_search) > 0 :
            filtered_query = search_filtered_query(q_search)
            conds = []
            if filtered_query:
                for r in filtered_query:
                    conds.append((Q(member__first_name__icontains=r) | Q(member__last_name__icontains=r) | Q(member__email__icontains=r) | Q(member__profile__phone__icontains=r)))
            if conds:
                query = conds.pop()
                for qrow in conds: query &= qrow
                queryset = queryset.filter(query)
            
        q_user_type = self.request.GET.get('user_type', '')
        if len(q_user_type) > 0 :
            queryset = queryset.filter(Q(member__profile__user_type=q_user_type))
        
        
        # queryset = queryset.order_by('member', 'coach', '-created_at').distinct('member')
        queryset = queryset.order_by('-created_at').distinct()
        return queryset
        # return StudentsOfCoach.objects.filter(coach=self.request.user).order_by('-created_at')
    
    # get list get_all_students
    @action(methods=["GET"], detail=False, url_path="get_all_students", url_name="get_all_students")
    def get_all_students(self, request, *args, **kwargs):
        
        queryset = User.objects.filter(
            # Q(is_active=True),  # User active
            Q(groups__name__in=[settings.GROUP_NAME['MEMBER'], settings.GROUP_NAME['COACH'], settings.GROUP_NAME['ADMIN']]),
        )
        
        q_search = self.request.GET.get('search', None)
        if q_search is not None:
            filtered_query = search_filtered_query(q_search)
            conds = []
            if filtered_query:
                for r in filtered_query:
                    conds.append((Q(first_name__icontains=r)|Q(last_name__icontains=r)|Q(email__icontains=r)))
            if conds:
                query = conds.pop()
                for qrow in conds: query &= qrow
                queryset = queryset.filter(query)

        queryset = queryset.distinct()
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = AllStudentSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = AllStudentSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    # get list get_all_coachs
    @action(methods=["GET"], detail=False, url_path="get_all_coachs", url_name="get_all_coachs")
    def get_all_coachs(self, request, *args, **kwargs):
        
        queryset = User.objects.filter(
            # Q(is_active=True),  # User active
            Q(groups__name__in=[settings.GROUP_NAME['COACH']]),
        )
        
        q_search = self.request.GET.get('search', None)
        if q_search is not None:
            filtered_query = search_filtered_query(q_search)
            conds = []
            if filtered_query:
                for r in filtered_query:
                    conds.append((Q(first_name__icontains=r)|Q(last_name__icontains=r)|Q(email__icontains=r)))
            if conds:
                query = conds.pop()
                for qrow in conds: query &= qrow
                queryset = queryset.filter(query)

        queryset = queryset.distinct()
        
        q_without_pagination = self.request.GET.get('without_pagination', 'false')
        if q_without_pagination == 'true':
            serializer = AllStudentSerializer(queryset, many=True)
            return Response(serializer.data)
        else :
            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = AllStudentSerializer(page, many=True)
                return self.get_paginated_response(serializer.data)

            serializer = AllStudentSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
    
    # get list get_coach
    @action(methods=["GET"], detail=False, url_path="get_coach", url_name="get_coach")
    def get_coach(self, request, *args, **kwargs):
        q_coach = self.request.GET.get('coach', None)
        if q_coach is None:
            return Response({'detail': 'Missing Coach ID'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            queryset = User.objects.get(
                Q(is_active=True),  # User active
                Q(id=q_coach),
            )

            serializer = UserSerializer(queryset)
            return Response(serializer.data)
        except User.DoesNotExist:
            return Response({'detail': 'Not Found'}, status=status.HTTP_400_BAD_REQUEST)
    
    # get list filter_members
    @action(methods=["GET"], detail=False, url_path="filter_members", url_name="filter_members")
    def filter_members(self, request, *args, **kwargs):
        q_search = self.request.GET.get('search')
        if not q_search:
            return Response({'detail': 'Missing params'}, status=status.HTTP_400_BAD_REQUEST)
        
        queryset = User.objects.filter(
            # Q(is_active=True),  # User active
            Q(groups__name__in=[settings.GROUP_NAME['MEMBER']]), # User is member
            # (
            #     Q(email__icontains=q_search) | # email filter
            #     Q(first_name__icontains=q_search) | # first_name filter
            #     Q(last_name__icontains=q_search) # last_name filter
            # )
        )
        
        if q_search is not None:
            filtered_query = search_filtered_query(q_search)
            conds = []
            if filtered_query:
                for r in filtered_query:
                    conds.append((Q(first_name__icontains=r)|Q(last_name__icontains=r)|Q(email__icontains=r)))
            if conds:
                query = conds.pop()
                for qrow in conds: query &= qrow
                queryset = queryset.filter(query)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = UserSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = UserSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)


    # get list all lesson of member
    @action(methods=["GET"], detail=False, url_path="list_lesson_of_members", url_name="list_lesson_of_members")
    def list_lesson_of_members(self, request, *args, **kwargs):
        pk = kwargs['pk']
        if pk:
            # try:
                queryset = LessonsOfStudent.objects.filter(students_of_coach__member=pk).order_by('-created_at')
                page = self.paginate_queryset(queryset)
                if page is not None:
                    serializer = LessonsOfStudentSerializer(page, many=True)
                    return self.get_paginated_response(serializer.data)

                serializer = LessonsOfStudentSerializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            # except:
            #     return Response({'detail': 'Error'}, status=status.HTTP_400_BAD_REQUEST)

        else:
            return Response({'detail': 'Missing Member ID'}, status=status.HTTP_400_BAD_REQUEST)

    # send_invite
    @action(methods=["POST"], detail=False, url_path="send_invite", url_name="send_invite")
    def send_invite(self, request, *args, **kwargs):
        # # send mail via zapply
        try:
            user = request.user
            _email = request.data.get('email', None).lower()
            _user_type = request.data.get('user_type', Profile.ONLINE_CLIENT)
            _first_name = request.data.get('first_name')
            _last_name = request.data.get('last_name')
            _password = request.data.get('password')
                    
            if _email is None:
                return Response({'detail': 'Email can not empty'}, status=status.HTTP_400_BAD_REQUEST)

            try:
                User.objects.get(email=_email)
                return Response({'detail': 'User ready exists'}, status=status.HTTP_400_BAD_REQUEST)
            except User.DoesNotExist:
                pass

             # check CRM email exist
            _find_leads_by_email = find_leads_by_email_json(_email)
            if 'result' in _find_leads_by_email and _find_leads_by_email['leads'] and len(_find_leads_by_email['leads']) > 0:
                profile_zapply_token = _find_leads_by_email['leads'][0]
            else:

                # Create CRM
                create_profile_zapply_data = {
                    'first_name': _first_name,
                    'last_name': _last_name,
                    'email': _email,
                    'profile': {}
                }
                create_profile_zapply = create_profile_via_zapply(create_profile_zapply_data)
                if 'result' in create_profile_zapply and create_profile_zapply['result']:
                    profile_zapply_token = create_profile_zapply['token']
                    

            # Create user
            invite_user = User(
                email=_email, 
                username=_email,
                first_name=_first_name, 
                last_name=_last_name
            )
            invite_user.set_password(_password)
            invite_user.is_active = True
            invite_user.is_staff = False
            invite_user.save()

            # Create Profile
            invite_profile = Profile(
                user=invite_user, 
                token_lead=profile_zapply_token,
                user_type=_user_type,
                invited=True,
            )
            invite_profile.save()

            # Create students of coach
            students_of_coach = StudentsOfCoach.objects.create(coach=user,member=invite_user)
            students_of_coach.save()

            # add user to group -- default is member
            member_group = Group.objects.get(name=settings.GROUP_NAME['MEMBER'])
            member_group.user_set.add(invite_user)
            account_setup_url = "/register?inviteBy={invite_by}&inviteEmail={invite_email}&user_type={user_type}".format(invite_email=invite_user.email, invite_by=user.email, user_type=_user_type)
            
            # # send mail via zapply
            # send_data = {
            #     "id": profile_zapply_token,
            #     "template": "lead-invite",
            #     "sender_first_name": user.first_name,
            #     "account_setup_url": account_setup_url,
            #     "member_section_url": settings.FRONTEND_SITE_URL
            # }
            send_data = {
                "id": profile_zapply_token,
                "template": "lead-welcome-invite",
                "password": _password
            }
            send_mail_zapply = send_email_via_zapply(send_data)
            if send_mail_zapply and send_mail_zapply['result'] == True:
                return Response({'email': invite_user.email}, status=status.HTTP_200_OK)
        except:
            return Response({'detail': 'Server errors'}, status=status.HTTP_400_BAD_REQUEST)
    

    # re_send_invite
    @action(methods=["POST"], detail=False, url_path="re_send_invite", url_name="re_send_invite")
    def re_send_invite(self, request, *args, **kwargs):
        try:
            user = request.user
            _email = request.data['email'].lower()

            # get student of user
            students_of_coach = StudentsOfCoach.objects.get(coach=user, member__email=_email)
            _user_type = students_of_coach.member.profile.user_type
            account_setup_url = "/register?inviteBy={invite_by}&inviteEmail={invite_email}&user_type={user_type}".format(invite_email=students_of_coach.member.email, invite_by=user.email, user_type=_user_type)
            
            send_data = {
                "id": students_of_coach.member.profile.token_lead,
                "template": "lead-invite",
                "sender_first_name": students_of_coach.coach.first_name,
                "account_setup_url": account_setup_url,
                "member_section_url": settings.FRONTEND_SITE_URL
            }
            send_mail_zapply = send_email_via_zapply(send_data)
            if send_mail_zapply and send_mail_zapply['result'] == True:
                print("re_send_invite_success:", students_of_coach.member.email)
                return Response({'email': students_of_coach.member.email}, status=status.HTTP_200_OK)
            return Response({}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as err:
            print("re_send_invite_execpt:", str(err))
            return Response({}, status=status.HTTP_400_BAD_REQUEST)
    
    # set_member_free
    @action(methods=["POST"], detail=False, url_path="set_member_free", url_name="set_member_free")
    def set_member_free(self, request, *args, **kwargs):
        try:
            students_of_coach_id = request.data['students_of_coach']
            free_expiration_date = request.data.get('free_expiration_date')
            current_user = request.user
            students_of_coach = StudentsOfCoach.objects.get(pk=students_of_coach_id)
            if students_of_coach.coach == current_user and free_expiration_date:
                profile = Profile.objects.get(user=students_of_coach.member)
                # _expiration = now() + timedelta(days=365)
                # profile.free_expiration_date = _expiration if free_expiration_date == True else None
                profile.free_expiration_date = free_expiration_date
                profile.save()
                serializer_query = StudentsOfCoachSerializer(students_of_coach)
                return Response(serializer_query.data, status=status.HTTP_200_OK)   
            return Response({'detail': 'You have not permission for action'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as err:
            print("set_member_free: ", str(err))
            return Response({'detail': 'Error'}, status=status.HTTP_404_NOT_FOUND)
    
    # update_student
    @action(methods=["POST"], detail=False, url_path="update_student", url_name="update_student")
    def update_student(self, request, *args, **kwargs):
        try:
            _user_id = request.data.get('user_id')
            try:
                profile = Profile.objects.get(user__id=_user_id)
                # set user profile type
                _user_type = request.data.get('user_type', None)
                if _user_type is not None:
                    profile.user_type = _user_type
                
                # set user active
                _user_active = request.data.get('user_active', None)
                if _user_active is not None:
                    profile.user.is_active = _user_active == 1
                    profile.user.save()
                
                # set password
                _new_password = request.data.get('new_password', None)
                _repeat_password = request.data.get('repeat_password', None)
                if _new_password is not None and _repeat_password is not None and _repeat_password == _new_password:
                    profile.user.set_password(_new_password)
                    profile.user.save()
                    
                # set groups
                _groups = request.data.get('groups', None)
                if _groups is not None:
                    profile.user.groups.clear()
                    for group_name in _groups:
                        try:
                            my_group = Group.objects.get(name=group_name) 
                            my_group.user_set.add(profile.user)
                        except:
                            pass
                
                # save profile
                profile.save()
                
                serializer_query = ProfileSerializer(profile)
                return Response(serializer_query.data, status=status.HTTP_200_OK)   
            except Profile.DoesNotExist:
                return Response({'detail': 'User does not exist'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as err:
            print("switch_user_type: ", str(err))
            return Response({'detail': 'Error'}, status=status.HTTP_404_NOT_FOUND)

    # get list all member
    @action(methods=["GET"], detail=False, url_path="get_all_member", url_name="get_all_member")
    def get_all_member(self, request, *args, **kwargs):
        queryset = StudentsOfCoach.objects.filter(coach=self.request.user).order_by('-id')
        serializer_query = StudentsOfCoachSerializer(queryset, many=True)
        return Response(serializer_query.data, status=status.HTTP_200_OK)   

    # get list filter_students
    @action(methods=["GET"], detail=False, url_path="filter_students", url_name="filter_students")
    def filter_students(self, request, *args, **kwargs):
        queryset = StudentsOfCoach.objects.filter(coach=self.request.user).order_by('-id')
        
        q_search = self.request.GET.get('search', '')
        if len(q_search) > 0 :
            words = re.split(r"[-;,.\s]\s*", q_search)
            query = Q()
            for word in words:
                query |= (Q(member__first_name__icontains=word) | Q(member__last_name__icontains=word) | Q(member__email__icontains=word) | Q(member__profile__phone__icontains=word))
            queryset = queryset.filter(query).order_by("id").distinct()

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = StudentsOfCoachSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = StudentsOfCoachSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    # get list filter_students not pagination
    @action(methods=["GET"], detail=False, url_path="filter_students_not_pagination", url_name="filter_students_not_pagination")
    def filter_students_not_pagination(self, request, *args, **kwargs):
        queryset = StudentsOfCoach.objects.filter(coach=self.request.user).order_by('-id')
        
        q_search = self.request.GET.get('search', '')
        if len(q_search) > 0 :
            words = re.split(r"[-;,.\s]\s*", q_search)
            query = Q()
            for word in words:
                query |= (Q(member__first_name__icontains=word) | Q(member__last_name__icontains=word) | Q(member__email__icontains=word) | Q(member__profile__phone__icontains=word))
            queryset = queryset.filter(query).order_by("id").distinct()
        
        serializer = StudentsOfCoachSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)  
        



# =========================
# LessonsOfStudent 
# =========================

class LessonsOfStudentViewSet(viewsets.ModelViewSet):
    queryset = LessonsOfStudent.objects.all()
    serializer_class = LessonsOfStudentSerializer
    permission_classes = [IsAuthenticated, IsCoach]

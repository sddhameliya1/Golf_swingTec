import json
from django.utils.timezone import now, timedelta
from django.shortcuts import render
from django.conf import settings
from requests.api import request
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User, Group, Permission
from django.db.models import Q, Prefetch, query
from collections import OrderedDict
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.pagination import PageNumberPagination
from rest_framework import viewsets
from django.shortcuts import get_object_or_404

from golf_swings.models import GolfSwing, GolfSwingVideo, GolfSwingPaymentItem, GolfSwingPaymentLog, GolfSwingToken, GolfSwingTokenType
from api.models import StudentsOfCoach
from .serializers import GolfSwingPaymentItemSerializer, GolfSwingSerializer, GolfSwingPaymentLogSerializer, GolfSwingTokenSerializer, GolfSwingTokenTypeSerializer
from api import status_http
from api.permissions import IsCoach, IsCoachMember
from api.zapply_lib import send_email_via_zapply

import logging

logger = logging.getLogger(__name__)

class GolfSwingViewSet(viewsets.ModelViewSet):
    queryset = GolfSwing.objects.all()
    serializer_class = GolfSwingSerializer
    permission_classes = [IsAuthenticated]
    # permission_classes = []

    def get_permissions(self):
        if self.action == 'create' or self.action == 'update' or self.action == 'destroy':
            return [IsAuthenticated(), IsCoachMember(),]
        if self.action == 'golf_swing_get_all':
            return [IsCoach(),]
        return [IsAuthenticated()]

    def list(self, request, *args, **kwargs):
        # queryset = GolfSwing.objects.filter(user=request.user).order_by('-created_at')
        
        q_student = self.request.GET.get('student')
        if q_student: # Coach
            queryset = GolfSwing.objects.filter(Q(user__id=q_student) & Q(status__in=[GolfSwing.SUBMITTED_TYPE])).order_by('-created_at')
        else: # Student
            queryset = GolfSwing.objects.filter(Q(user=request.user) & Q(status__in=[GolfSwing.DRAFT_TYPE, GolfSwing.SUBMITTED_TYPE])).order_by('-created_at')

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    def retrieve(self, request, pk, **kwargs):
        try:
            queryset = GolfSwing.objects.get(pk=pk)
            serializer = GolfSwingSerializer(queryset)
            return Response(serializer.data)
        except:
            return Response({'detail': 'Golf Swing Not Found'}, status=status.HTTP_404_NOT_FOUND)
    
    def update(self, request, pk, format=None):
        try:
            queryset = GolfSwing.objects.get(pk=pk)
            datas = request.data
            serializer = GolfSwingSerializer(queryset, data=datas)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except:
            return Response({'detail': 'Golf Swing Not Found'}, status=status.HTTP_404_NOT_FOUND)
    
    def destroy(self, request, pk, format=None):
        try:
            queryset = GolfSwing.objects.get(pk=pk)
            if request.user and request.user.groups.filter(name=settings.GROUP_NAME['COACH']).exists():
                queryset.delete()
                return Response(status=status.HTTP_204_NO_CONTENT)
            if queryset.status != GolfSwing.DRAFT_TYPE:
                return Response({'detail': 'Can not delete Golf Swing has been submit'}, status=status.HTTP_400_BAD_REQUEST)
            else:
                queryset.delete()
                return Response(status=status.HTTP_204_NO_CONTENT)
        except:
            return Response({'detail': 'Golf Swing Not Found'}, status=status.HTTP_404_NOT_FOUND)

    @action(methods=["POST"], detail=False, url_path="golf_swing_submit", url_name="golf_swing_submit")
    def golf_swing_submit(self, request, pk, *args, **kwargs):
        try:
            check_video_swing = GolfSwingVideo.objects.filter(golf_swing__id=pk).count()
            if check_video_swing == 0:
                return Response({'detail': 'No Golf Swing Video found. Can not submit'}, status=status.HTTP_404_NOT_FOUND)
            queryset = GolfSwing.objects.get(pk=pk)

            queryset.status = GolfSwing.SUBMITTED_TYPE
            queryset.save()

            # when swing is published we need to send an email to coach about the new swing needs evaluation 
            ## send mail to coach
            coach_of_student = StudentsOfCoach.objects.filter(member=request.user)
            
            send_admin_emails = settings.ADMIN_EMAILS_LIST.split("|") if settings.ADMIN_EMAILS_LIST else []
            print("send_admin_emails: ", send_admin_emails)
            send_coach_emails = ['%s <%s>' % (coach.coach.get_full_name(), coach.coach.email) for coach in coach_of_student]
            
            # send mail lesson announce 
            send_data = {
                "template" : "new_referral_announcement",
                "to": [*send_admin_emails, *send_coach_emails],
                "data": {
                    "student_name": queryset.user.get_full_name(),
                    "student_email": queryset.user.email,
                    "swing_uploaded": str(queryset.date),
                }
            }
            print("send_data: ", send_data)
            send_mail_zapply = send_email_via_zapply(send_data, 'email_lead_template')
            logger.info('========== after send mail: {0}'.format(send_mail_zapply))
            print('===send_mail_zapply', send_mail_zapply)

            serializer = GolfSwingSerializer(queryset)
            return Response(serializer.data)

            # # minus token when submit golfswing
            # check_token = GolfSwingToken.objects.filter(Q(user=request.user) & Q(used=False) & Q(valid_till__gte=now())).first()
            # if check_token:
            #     check_token.used = True
            #     check_token.save()

            #     queryset.status = GolfSwing.SUBMITTED_TYPE
            #     queryset.save()
            #     # when swing is published we need to send an email to coach about the new swing needs evaluation 
            #     ## send mail to coach
            #     coach_of_student = StudentsOfCoach.objects.filter(member=request.user)
            #     for coach in coach_of_student:
            #         pass # send email

            #     serializer = GolfSwingSerializer(queryset)
            #     return Response(serializer.data)
            # else:
            #     return Response({'detail': 'Can not submit, no token'}, status=status.HTTP_404_NOT_FOUND)
        except:
            return Response({'detail': 'Golf Swing Not Found'}, status=status.HTTP_404_NOT_FOUND)

    @action(methods=["DELETE"], detail=False, url_path="delete_swings_video", url_name="delete_swings_video")
    def delete_swings_video(self, request, pk, *args, **kwargs):
        try:
            queryset = GolfSwingVideo.objects.get(pk=pk)
            queryset.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except:
            return Response({'detail': 'Golf Swing Video Not Found'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(methods=["GET"], detail=False, url_path="get_last_draft", url_name="get_last_draft")
    def get_last_draft(self, request, *args, **kwargs):
        try:
            queryset = GolfSwing.objects.filter(Q(user=request.user) & Q(status=GolfSwing.DRAFT_TYPE)).first()
            serializer = GolfSwingSerializer(queryset)
            return Response(serializer.data)
        except:
            return Response({'detail': 'Golf Swing Video Not Found'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(methods=["GET"], detail=False, url_path="get_payment_items", url_name="get_payment_items")
    def get_payment_items(self, request, *args, **kwargs):
        # try:
        queryset = GolfSwingPaymentItem.objects.all()
        serializer = GolfSwingPaymentItemSerializer(queryset, many=True)
        return Response(serializer.data)
        # except:
        #     return Response({'detail': 'Not Found'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(methods=["GET"], detail=False, url_path="golf_swing_get_all", url_name="golf_swing_get_all")
    def golf_swing_get_all(self, request, *args, **kwargs):
        # queryset = GolfSwing.objects.filter(~Q(status=GolfSwing.DRAFT_TYPE)).order_by('-status', '-created_at')
        queryset = GolfSwing.objects.filter(
                Q(status=GolfSwing.SUBMITTED_TYPE) &
                Q(user__groups__name__in=[settings.GROUP_NAME['MEMBER']])
            ).order_by('-status', '-created_at')
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

class PaymentLogsViewSet(viewsets.ModelViewSet):
    # queryset = PaymentLog.objects.all()
    serializer_class = GolfSwingPaymentLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return GolfSwingPaymentLog.objects.filter(user=self.request.user).order_by('-created_at')

class GolfSwingTokenViewSet(viewsets.ModelViewSet):
    # queryset = GolfSwingToken.objects.all()
    serializer_class = GolfSwingTokenSerializer
    permission_classes = [IsCoach]

    def get_queryset(self):
        user_id = self.request.query_params.get('user_id')
        # return GolfSwingToken.objects.filter(
        #     Q(user_id=user_id) & 
        #     Q(used=False) & 
        #     Q(valid_till__gte=now())
        # ).order_by('valid_till')
        try:
            # coach = self.request.user
            # students_of_coach = StudentsOfCoach.objects.get(coach=coach, member__id=user_id)
            # member = students_of_coach.member
            
            member = User.objects.get(pk=user_id)
            return GolfSwingToken.available_token(member).order_by('valid_till')
        except StudentsOfCoach.DoesNotExist:
            # return Response([{'detail': 'User Not Found'}], status=status.HTTP_404_NOT_FOUND)
            return []

    @action(methods=["POST"], detail=False, url_path="add_more_tokens", url_name="add_more_tokens")
    def add_more_tokens(self, request, *args, **kwargs):
        current_user = request.user
        user_id = request.data.get('user_id')
        tokens = request.data.get('tokens')
        valid_till = request.data.get('valid_till')
        token_type = request.data.get('token_type')
        try:
            user = User.objects.get(id=user_id)
            # valid_till = now() + timedelta(365*3)
            try:
                token_type_query = GolfSwingTokenType.objects.get(pk=token_type)
                for i in range(tokens):
                    GolfSwingToken.objects.create(user=user, valid_till=valid_till, token_type=token_type_query, given_by=current_user)
                return Response({'detail': 'Success'})
            except GolfSwingTokenType.DoesNotExist:
                return Response({'detail': 'Token Type Not Found'}, status=status.HTTP_404_NOT_FOUND)
        except User.DoesNotExist:
            return Response({'detail': 'User Not Found'}, status=status.HTTP_404_NOT_FOUND)

    @action(methods=["GET"], detail=False, url_path="get_all_token_type", url_name="get_all_token_type")
    def get_all_token_type(self, request, *args, **kwargs):
        queryset = GolfSwingTokenType.objects.all()
        serializer = GolfSwingTokenTypeSerializer(queryset, many=True)
        return Response(serializer.data)

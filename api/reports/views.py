import json
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User
from django.db.models import Q, Sum, F
# from collections import OrderedDict
from rest_framework import viewsets
# from datetime import datetime
from django.utils.timezone import now, timedelta
from django.db.models import Count
# import re

# from api.custom_pagination import LibraryCustomPagination
# from api.models import StudentsOfCoach, Lesson, LessonsOfStudent, Profile
from api.models import *
from golf_swings.models import *
from api.golf_swings.serializers import GolfSwingPaymentLogSerializer
from .serializers import *
# from api.lessons.serializers import LessonListSerializer
# from api import status_http
from api.permissions import IsCoach
from api.helpers import TABLE_TOTAL_ROW_CLASS, TABLE_TOTAL_ROW_TYPE
from django.core.paginator import Paginator
# =========================
# REPORTS 
# =========================

class PageviewViewSet(viewsets.ModelViewSet):
    serializer_class = PageViewSerializer
    permission_classes = [IsAuthenticated]


class ReportsViewSet(viewsets.ModelViewSet):
    # serializer_class = StudentsOfCoachSerializer
    permission_classes = [IsAuthenticated, IsCoach]

    # reports__number_of_lessons_given
    @action(methods=["GET"], detail=False, url_path="reports__number_of_lessons_given", url_name="reports__number_of_lessons_given")
    def reports__number_of_lessons_given(self, request, *args, **kwargs):
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        q_online_users_only = self.request.GET.get('online_users_only', 'false')
        
        if q_date_from is None:
            return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_to is None:
            return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        coachs_list = User.objects.filter(
            Q(is_active=True),  # User active
            Q(groups__name__in=[settings.GROUP_NAME['COACH']]), # User is member
        )
        
        queryset = coachs_list.values('id', 'email', 'first_name', 'last_name')
        
        for item in queryset:
            golf_swing_token_log_users = GolfSwingTokenLog.filter_by_lessons().filter(
                Q(created_by__id=item['id']),
                Q(created_at__range=[q_date_from, q_date_to])
            )
            
            if q_online_users_only is True:
                golf_swing_token_log_users = golf_swing_token_log_users.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))

            golf_swing_token_log_users = golf_swing_token_log_users.values('token_type').annotate(count=Count('token_type')).order_by()
        
            # golf_swing_token_types = GolfSwingTokenType.objects.filter(add_only_first_time=False).values('id', 'name')
            # for token_type in golf_swing_token_types:
            #     token_type['count'] = GolfSwingTokenLog.objects.filter(token_type__id=token_type['id'], created_by__id=item['id']).count()
                
            item['revenues'] = golf_swing_token_log_users
        
        
        total_revenues = GolfSwingTokenLog.filter_by_lessons().filter(
                Q(created_by__id__in=coachs_list.values('id')),
                Q(created_at__range=[q_date_from, q_date_to])
            )
        if q_online_users_only is True:
            total_revenues = total_revenues.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
        total_revenues = total_revenues.values('token_type').annotate(count=Count('token_type')).order_by()
        
        _total_item = {
            'id': 0,
            'type': TABLE_TOTAL_ROW_TYPE,
            '_classes': TABLE_TOTAL_ROW_CLASS,
            'revenues': total_revenues,
        }
        page = self.paginate_queryset(queryset)
        page.append(_total_item)
        if page is not None:
            serializer = NumberOfLessonsGivenSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = NumberOfLessonsGivenSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    # reports__lesson_of_coach
    @action(methods=["GET"], detail=False, url_path="reports__lesson_of_coach", url_name="reports__lesson_of_coach")
    def reports__lesson_of_coach(self, request, *args, **kwargs):
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        q_online_users_only = self.request.GET.get('online_users_only', 'false') == 'true'
        q_coach = self.request.GET.get('coach', None)
        
        if q_coach is None:
            return Response({'detail': 'Missing Coach ID'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_from is None:
            return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_to is None:
            return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        query = GolfSwingTokenLog.filter_by_lessons().filter(
            Q(created_by__isnull=False),
            Q(created_at__range=[q_date_from, q_date_to]),
            Q(created_by__id=q_coach),
        )        
        
        if q_online_users_only is True:
            query = query.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
        
        query = query.order_by('-created_at').distinct()
                     
        new_lessons_page = self.paginate_queryset(query)
        new_lessons_serializer = LessonOfCoachSerializer(new_lessons_page, many=True)
        return self.get_paginated_response(new_lessons_serializer.data)

    # reports__revenue_broken_down_by_product
    @action(methods=["GET"], detail=False, url_path="reports__revenue_broken_down_by_product", url_name="reports__revenue_broken_down_by_product")
    def reports__revenue_broken_down_by_product(self, request, *args, **kwargs):
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        
        if q_date_from is None:
            return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_to is None:
            return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        queryset = GolfSwingPaymentItem.objects.all().values('id', 'name', 'type', 'price')
        
        # total_revenue = 0
        # total_sold = 0
        
        for item in queryset:
            _active_golf_swing_payment_log = GolfSwingPaymentLog.objects.filter(
                Q(payment_type__id=item['id']),
                Q(last_time_billing__range=[q_date_from, q_date_to]),
                Q(last_time_billing__lt=now()),
                # Q(created_at__range=[q_date_from, q_date_to]),
                # Q(created_at__lt=now()),
                # Q(
                #     Q(trial_ended_at__isnull=True) | 
                #     Q(trial_ended_at__lte=now())
                # ),
                Q(
                    Q(ended_at__isnull=True) | 
                    Q(ended_at__gte=now())
                )
            )
            # _total_golf_swing_payment_log = golf_swing_payment_log.count()
            # total_sold += _total_golf_swing_payment_log
            # total_revenue += (_total_golf_swing_payment_log * item['price'])

            # for token_type in golf_swing_token_types:
                # token_type['count'] = GolfSwingTokenLog.objects.filter(token_type__id=token_type['id'], created_by__id=item['id']).count()
            
            _active_golf_swing_payment_log = _active_golf_swing_payment_log.count()
            item['sold'] = _active_golf_swing_payment_log
            item['revenue'] = _active_golf_swing_payment_log * item['price']
        
        _total_payment_logs = GolfSwingPaymentLog.objects.filter(
            Q(started_at__isnull=False),
            Q(last_time_billing__range=[q_date_from, q_date_to]),
            Q(last_time_billing__lt=now()),
            # Q(created_at__range=[q_date_from, q_date_to]),
            # Q(created_at__lt=now()),
            # Q(
            #     Q(trial_ended_at__isnull=True) | 
            #     Q(trial_ended_at__lte=now())
            # ),
            Q(
                Q(ended_at__isnull=True) | 
                Q(ended_at__gte=now())
            )
        )
        _total_revenue = _total_payment_logs.aggregate(Sum('payment_type__price')).get('payment_type__price__sum', 0)
        _total_sold = _total_payment_logs.count()
        
        _total_item = {
            'type': TABLE_TOTAL_ROW_TYPE,
            '_classes': TABLE_TOTAL_ROW_CLASS,
            'revenue': _total_revenue,
            'sold': _total_sold,
        }
        results = list(queryset)
        results.append(_total_item)
        
        return Response(results, status=status.HTTP_200_OK)

    # reports__users_canceled_subscription
    @action(methods=["GET"], detail=False, url_path="reports__users_canceled_subscription", url_name="reports__users_canceled_subscription")
    def reports__users_canceled_subscription(self, request, *args, **kwargs):
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        
        if q_date_from is None:
            return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_to is None:
            return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        payment_logs = GolfSwingPaymentLog.objects.filter(
            payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE,
            ended_at__isnull=False,
            ended_at__range=[q_date_from, q_date_to], 
            # ended_at__lt=now()
        )
        
        _total_payment_logs = payment_logs.order_by('ended_at').count()
        _total_item = {
            'type': TABLE_TOTAL_ROW_TYPE,
            'total': _total_payment_logs,
            '_classes': TABLE_TOTAL_ROW_CLASS,
        }
        
        queryset = payment_logs.order_by('ended_at')
        page = self.paginate_queryset(queryset)
        page.append(_total_item)
        if page is not None:
            serializer = GolfSwingPaymentLogReportSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = GolfSwingPaymentLogReportSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    # reports__payment_logs
    @action(methods=["GET"], detail=False, url_path="reports__payment_logs", url_name="reports__payment_logs")
    def reports__payment_logs(self, request, *args, **kwargs):
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        q_payment_type = self.request.GET.get('payment_type', None)
        
        if q_date_from is None:
            return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_to is None:
            return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        payment_logs = GolfSwingPaymentLog.objects.filter(
            Q(last_time_billing__range=[q_date_from, q_date_to]),
            Q(last_time_billing__lt=now()),
            # Q(created_at__range=[q_date_from, q_date_to]),
            # Q(created_at__lt=now()),
        )
        
        if q_payment_type:
            payment_logs = payment_logs.filter(payment_type__id=q_payment_type)
        
        payment_logs = payment_logs.order_by('created_at')
        
        # _total_payment_logs = payment_logs.count()
        _total_payment_logs = payment_logs.filter(
            Q(
                Q(ended_at__isnull=True) | 
                Q(ended_at__gte=now())
            ),
            # Q(
            #     Q(trial_ended_at__isnull=True) |
            #     Q(trial_ended_at__lte=now())
            # ),    
        ).aggregate(Sum('payment_type__price')).get('payment_type__price__sum', 0)
        _total_item = {
            'type': TABLE_TOTAL_ROW_TYPE,
            'total': _total_payment_logs,
            '_classes': TABLE_TOTAL_ROW_CLASS,
        }
        
        queryset = payment_logs
        page = self.paginate_queryset(queryset)
        page.append(_total_item)
        if page is not None:
            serializer = GolfSwingPaymentLogReportSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = GolfSwingPaymentLogReportSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    # reports__pageview
    @action(methods=["GET"], detail=False, url_path="reports__pageview", url_name="reports__pageview")
    def reports__pageview(self, request, *args, **kwargs):
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        
        if q_date_from is None:
            return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_to is None:
            return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        queryset = PageView.objects.filter(
            created_at__range=[q_date_from, q_date_to]
        ).values('path_name').annotate(count=Count('path_name')).order_by('-count')
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = PageViewReportSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = PageViewReportSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    # reports__at_risk_report
    @action(methods=["GET"], detail=False, url_path="reports__at_risk_report", url_name="reports__at_risk_report")
    def reports__at_risk_report(self, request, *args, **kwargs):
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        
        if q_date_from is None:
            return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_to is None:
            return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        golf_swing_tokens = GolfSwingToken.objects.filter(
            # Q(created_at__range=[q_date_from, q_date_to]),
            Q(valid_till__range=[q_date_from, q_date_to]),
            Q(given_by__isnull=True), # Give by coach
            Q(payment__isnull=False), # Give by coach
            Q(used=False),
            Q(valid_till__lt=now()),
        )
        
        _total_golf_swing_tokens = golf_swing_tokens.count()
        _total_item = {
            'type': TABLE_TOTAL_ROW_TYPE,
            'total': _total_golf_swing_tokens,
            '_classes': TABLE_TOTAL_ROW_CLASS,
        }
        
        queryset = golf_swing_tokens
        page = self.paginate_queryset(queryset)
        page.append(_total_item)
        if page is not None:
            serializer = GolfSwingTokenReportSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = GolfSwingTokenReportSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    # reports__dashboard_report
    @action(methods=["GET"], detail=False, url_path="reports__dashboard_report", url_name="reports__dashboard_report")
    def reports__dashboard_report(self, request, *args, **kwargs):
        RESULTS = {}
        
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        q_online_users_only = self.request.GET.get('online_users_only', 'false') == 'true'
        
        if q_date_from is None:
            return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_to is None:
            return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        
        # MEMBERS - count user role is member
        members = User.objects.filter(
            Q(is_active=True),  # User active
            Q(profile__invited=False),  # User invited
            Q(groups__name__in=[settings.GROUP_NAME['MEMBER']]), # User is member)\
        )
        
        if q_online_users_only is True:
            members = members.filter(Q(profile__user_type=Profile.ONLINE_CLIENT))
            
        RESULTS['members'] = {
            'new': members.filter(
                Q(date_joined__range=[q_date_from, q_date_to])
            ).count(),
            'total': members.count(),
        }
        
        # STUDENTS - count membership
        students = members.filter(
            Q(is_active=True),  # User active
            Q(user_payment_log_golf_swing__isnull=False),
            Q(user_payment_log_golf_swing__payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE),
            Q(
                Q(user_payment_log_golf_swing__ended_at__isnull=True) | 
                Q(user_payment_log_golf_swing__ended_at__gte=now())
            )
        ).distinct()
        
        expired_payment_logs = GolfSwingPaymentLog.get_expired_membership_logs()
        expired_payment_logs = expired_payment_logs.filter(
            Q(ended_at__range=[q_date_from, q_date_to]),
            Q(ended_at__lte=now()),
        )
            
        students__new = students.filter(
            Q(user_payment_log_golf_swing__started_at__range=[q_date_from, q_date_to])
        )
    
        students__totals = GolfSwingPaymentLog.get_active_membership_logs().filter(
            Q(trial_ended_at__lte=now()),
        )
        
        if q_online_users_only is True:
            expired_payment_logs = expired_payment_logs.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
            students__totals = students__totals.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
        
        
        expired_payment_logs.distinct('user__id').order_by('user__id', '-created_at')
        students__totals.distinct('user__id').order_by('user__id', '-created_at')
        
        RESULTS['students'] = {
            'new': students__new.count(),
            'expired': expired_payment_logs.count(),
            # 'total': students.count(),
            'total': students__totals.count(),
        }
        
        #lessons_given
        lesson__golf_swing_token_logs = GolfSwingTokenLog.filter_by_lessons().filter(
            Q(created_by__isnull=False),
            Q(created_at__range=[q_date_from, q_date_to]),
        )
        
        if q_online_users_only is True:
            lesson__golf_swing_token_logs = lesson__golf_swing_token_logs.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
        
        lesson__golf_swing_token_logs = lesson__golf_swing_token_logs.distinct()
        
        RESULTS['lessons_given'] = {
            'free': lesson__golf_swing_token_logs.filter(
                    Q(token_type__is_free=True) | Q(token_type__add_only_first_time=True)
                ).count(),
            'paid': lesson__golf_swing_token_logs.filter(
                Q(token_type__is_free=False), Q(token_type__add_only_first_time=False)
            ).count(),
        }
        
        #total_revenue
        golf_swing_payment_log = GolfSwingPaymentLog.objects.filter(
            Q(started_at__isnull=False),
            # Q(created_at__range=[q_date_from, q_date_to]),
            # Q(created_at__range=[q_date_from, q_date_to]),
            Q(last_time_billing__range=[q_date_from, q_date_to]),
            # Q(
            #     Q(trial_ended_at__isnull=True) |
            #     Q(trial_ended_at__lte=now())
            # ),
            Q(
                Q(ended_at__isnull=True) | 
                Q(ended_at__gte=now())
            ), 
        )
        
        if q_online_users_only is True:
            golf_swing_payment_log = golf_swing_payment_log.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
            
            
        golf_swing_payment_log = golf_swing_payment_log.aggregate(Sum('payment_type__price')).get('payment_type__price__sum', 0)
        
        RESULTS['total_revenue'] = golf_swing_payment_log
        
        return Response(RESULTS, status=status.HTTP_200_OK)

    # reports__dashboard_report_type
    @action(methods=["GET"], detail=False, url_path="reports__dashboard_report_type", url_name="reports__dashboard_report_type")
    def reports__dashboard_report_type(self, request, *args, **kwargs):
        API_REPORTS__DASH_BOARD__TYPE_URL = {
            'coach_performance': 'coach-performance',
            'new_students': 'new-students',
            'new_lessons': 'new-lessons',
            'membership_purchases': 'membership-purchases',
            'token_purchases': 'token-purchases',
        };
        report_type = kwargs.get('report_type', None)
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        q_online_users_only = self.request.GET.get('online_users_only', 'false') == 'true'
        
        
        if q_date_from is None:
            return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        if q_date_to is None:
            return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        
        if report_type == API_REPORTS__DASH_BOARD__TYPE_URL['new_students']:
            members = User.objects.filter(
                Q(is_active=True),  # User active
                Q(profile__invited=False),  # User invited
                Q(groups__name__in=[settings.GROUP_NAME['MEMBER']]), # User is member)
                Q(date_joined__range=[q_date_from, q_date_to])
            )
            if q_online_users_only is True:
                members = members.filter(Q(profile__user_type=Profile.ONLINE_CLIENT))
                
            new_students = members.order_by('-date_joined')#.values('id', 'first_name', 'last_name', 'email', 'date_joined')
        
            new_students_page = self.paginate_queryset(new_students)
            new_students_serializer = UserReportDashboardSerializer(new_students_page, many=True)
            return self.get_paginated_response(new_students_serializer.data)
            
        if report_type == API_REPORTS__DASH_BOARD__TYPE_URL['token_purchases']:
            token_purchases = GolfSwingToken.objects.filter(
                Q(payment__payment_type__type=GolfSwingPaymentItem.ON_DEMAND_TYPE),
                # Q(created_at__range=[q_date_from, q_date_to]),
                Q(valid_till__range=[q_date_from, q_date_to]),
                Q(valid_till__lt=now()),
            )
            
            if q_online_users_only is True:
                token_purchases = token_purchases.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
            
            token_purchases = token_purchases.values(
                    'id', 'user__first_name', 'user__last_name', 'payment__payment_type', 'used',
                    'payment__payment_type__name', 'payment__paid_at', 'payment__payment_type__price', 'payment__payment_type__type',
                ).order_by('-created_at')
            
            token_purchases_page = self.paginate_queryset(token_purchases)
            token_purchases_serializer = TokenPurchasesReportDashboardSerializer(token_purchases_page, many=True)
            return  self.get_paginated_response(token_purchases_serializer.data)
        
        if report_type == API_REPORTS__DASH_BOARD__TYPE_URL['membership_purchases']:
            membership_purchases = GolfSwingPaymentLog.objects.filter(
                Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE),
                # Q(created_at__range=[q_date_from, q_date_to]),
                Q(started_at__range=[q_date_from, q_date_to]),
                Q(
                    Q(ended_at__isnull=True) | 
                    Q(ended_at__gte=now())
                )
            )
            
            if q_online_users_only is True:
                membership_purchases = membership_purchases.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
            
            membership_purchases = membership_purchases.values(
                    'id', 'user__first_name', 'user__last_name', #'payment_type',
                    'payment_type__name', 'paypal_log', 'paid_at', 'payment_type__price', 'payment_type__type',
                ).order_by('-created_at').distinct()
            
            
            membership_purchases_page = self.paginate_queryset(membership_purchases)
            membership_purchases_serializer = MembershipPurchasesReportDashboardSerializer(membership_purchases_page, many=True)
            return self.get_paginated_response(membership_purchases_serializer.data)
            
        if report_type == API_REPORTS__DASH_BOARD__TYPE_URL['new_lessons']:
            
            lesson_golf_swing_token_logs = GolfSwingTokenLog.filter_by_lessons().filter(
                Q(created_by__isnull=False),
                Q(created_at__range=[q_date_from, q_date_to]),
            )
            
            if q_online_users_only is True:
                lesson_golf_swing_token_logs = lesson_golf_swing_token_logs.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
            
            q_coach = self.request.GET.get('coach', None)
            if q_coach:
                lesson_golf_swing_token_logs = lesson_golf_swing_token_logs.filter(
                    Q(created_by__id=q_coach)
                )
            
            lesson_golf_swing_token_logs = lesson_golf_swing_token_logs.order_by('-created_at').annotate(
                    member_first_name=F('user__first_name'),
                    member_last_name=F('user__last_name'),
                    coach_first_name=F('created_by__first_name'),
                    coach_last_name=F('created_by__last_name'),
                    token_type_name=F('token_type__name'),
                ).values(
                    'member_first_name', 'member_last_name',
                    'coach_first_name', 'coach_last_name',
                    'token_type_name', 'created_at', 'id'
                )
                
            lessons = self.paginate_queryset(lesson_golf_swing_token_logs)
            lessons_serializer = NewLessonsReportDashboardSerializer(lessons, many=True)
            return self.get_paginated_response(lessons_serializer.data)
        
        if report_type == API_REPORTS__DASH_BOARD__TYPE_URL['coach_performance']:
            coach_performance = User.objects.filter(
                Q(is_active=True),  # User active
                Q(groups__name__in=[settings.GROUP_NAME['COACH']]),
            ).values('id', 'first_name', 'last_name', 'email').distinct()
            
            for coach in coach_performance:
                coach_students = StudentsOfCoach.objects.filter(
                    Q(coach__id=coach['id']),
                )
                    
                token_logs = GolfSwingTokenLog.objects.filter(
                    Q(created_by__id=coach['id']),
                    # Q(token_type__is_free=False),
                    # Q(token_type__add_only_first_time=False),
                    Q(created_at__range=[q_date_from, q_date_to]),
                )
                
                if q_online_users_only is True:
                    coach_students = coach_students.filter(Q(member__profile__user_type=Profile.ONLINE_CLIENT))
                    token_logs = token_logs.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
                    
                token_logs = token_logs.distinct()
                
                coach['lessons'] = token_logs.distinct().count()
                
                revenues =  token_logs.values(
                    'token_type', 'token_type__name', 'token_type__default_price'
                ).annotate(count=Count('token_type')).order_by()
                _total_revenue = 0
                for revenue in revenues:
                    _total_revenue += revenue['count'] * revenue['token_type__default_price']
                
                coach['revenue'] = _total_revenue
                coach['students'] = coach_students.count()
            
            page = self.paginate_queryset(coach_performance)
            if page is not None:
                serializer = NumberOfLessonsGivenSerializer(page, many=True)
                return self.get_paginated_response(serializer.data)

            serializer = NumberOfLessonsGivenSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

    # reports__members_report_type
    @action(methods=["GET"], detail=False, url_path="reports__members_report_type", url_name="reports__members_report_type")
    def reports__members_report_type(self, request, *args, **kwargs):
        API_REPORTS__MEMBERS_TYPE_URL = {
            'active': 'active',
            'expired': 'expired',
            'trial': 'trial',
        };
        members_type = kwargs.get('members_type', None)
        q_date_from = self.request.GET.get('date_from', None)
        q_date_to = self.request.GET.get('date_to', None)
        q_payment_type = self.request.GET.get('payment_type', None)
        q_online_users_only = self.request.GET.get('online_users_only', 'false') == 'true'
        
        # if q_date_from is None:
        #     return Response({'detail': 'Missing Date From'}, status=status.HTTP_400_BAD_REQUEST)
        # if q_date_to is None:
        #     return Response({'detail': 'Missing Date To'}, status=status.HTTP_400_BAD_REQUEST)
        
        payment_logs = GolfSwingPaymentLog.objects.all()
        
        if members_type == API_REPORTS__MEMBERS_TYPE_URL['active']:
            payment_logs = GolfSwingPaymentLog.get_active_membership_logs()
            # payment_logs = payment_logs.filter(
            #     Q(trial_ended_at__lte=now()),
            # )
            
        if members_type == API_REPORTS__MEMBERS_TYPE_URL['expired']:
            payment_logs = GolfSwingPaymentLog.get_expired_membership_logs()
            
        if members_type == API_REPORTS__MEMBERS_TYPE_URL['trial']:
            payment_logs = GolfSwingPaymentLog.get_active_membership_logs()
            payment_logs = payment_logs.filter(
                Q(trial_ended_at__gte=now()),
            )
            
        
        # payment_logs = payment_logs.filter(
        #     # Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE),
        #     # Q(created_at__range=[q_date_from, q_date_to]),
        #     # Q(created_at__lt=now()),
        # )
        
        if q_date_from and q_date_to:
            payment_logs = payment_logs.filter(Q(created_at__range=[q_date_from, q_date_to]))
        
        if q_payment_type:
            payment_logs = payment_logs.filter(payment_type__id=q_payment_type)
        
        # payment_logs = payment_logs.order_by('-created_at')
        
        if q_online_users_only is True:
            payment_logs = payment_logs.filter(Q(user__profile__user_type=Profile.ONLINE_CLIENT))
        
        _total_payment_logs = payment_logs.aggregate(Sum('payment_type__price')).get('payment_type__price__sum', 0)
        _total_item = {
            'type': TABLE_TOTAL_ROW_TYPE,
            'total': _total_payment_logs,
            '_classes': TABLE_TOTAL_ROW_CLASS,
        }
        
        
        if members_type == API_REPORTS__MEMBERS_TYPE_URL['expired']:
            payment_logs = payment_logs.distinct('user__id').order_by('user__id', '-ended_at')
        else:
            payment_logs = payment_logs.distinct('user__id').order_by('user__id', '-created_at')
        
        queryset = payment_logs
        page = self.paginate_queryset(queryset)
        page.append(_total_item)
        if page is not None:
            serializer = GolfSwingPaymentLogReportSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = GolfSwingPaymentLogReportSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
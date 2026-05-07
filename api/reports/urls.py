
from django.conf.urls import url, include
from django.urls import path


from .views import ReportsViewSet, PageviewViewSet

# Number Of Lessons Given
reports__number_of_lessons_given = ReportsViewSet.as_view({
    'get': 'reports__number_of_lessons_given'
})

reports__lesson_of_coach = ReportsViewSet.as_view({
    'get': 'reports__lesson_of_coach'
})

# Revenue broken down by product
reports__revenue_broken_down_by_product = ReportsViewSet.as_view({
    'get': 'reports__revenue_broken_down_by_product'
})

# users canceled subscription
reports__users_canceled_subscription = ReportsViewSet.as_view({
    'get': 'reports__users_canceled_subscription'
})

# payment logs
reports__payment_logs = ReportsViewSet.as_view({
    'get': 'reports__payment_logs'
})

# payment logs
reports__pageview = ReportsViewSet.as_view({
    'get': 'reports__pageview'
})

# at risk report
reports__at_risk_report = ReportsViewSet.as_view({
    'get': 'reports__at_risk_report'
})

# dashboard
reports__dashboard_report = ReportsViewSet.as_view({
    'get': 'reports__dashboard_report',
})

# dashboard Type
reports__dashboard_report_type = ReportsViewSet.as_view({
    'get': 'reports__dashboard_report_type',
})

# dashboard Type
reports__members_report_type = ReportsViewSet.as_view({
    'get': 'reports__members_report_type',
})

# page view 
pageview_create = PageviewViewSet.as_view({
    'post': 'create'
})

REPORT_SUB_URL = 'reports/'

# ======================== 
urlpatterns = [
    # ========== StudentsOfCoach
    path(REPORT_SUB_URL + 'number-of-lessons-given/', reports__number_of_lessons_given, name='number-of-lessons-given'),
    path(REPORT_SUB_URL + 'lesson-of-coach/', reports__lesson_of_coach, name='reports__lesson_of_coach'),
    path(REPORT_SUB_URL + 'revenue-broken-down-by-product/', reports__revenue_broken_down_by_product, name='revenue-broken-down-by-product'),
    path(REPORT_SUB_URL + 'users-canceled-subscription/', reports__users_canceled_subscription, name='users-canceled-subscription'),
    path(REPORT_SUB_URL + 'payment-logs/', reports__payment_logs, name='payment-logs'),
    path(REPORT_SUB_URL + 'at-risk-report/', reports__at_risk_report, name='at-risk-report'),
    path(REPORT_SUB_URL + 'pageview/', reports__pageview, name='reports__pageview'),
    path('pageview/', pageview_create, name='pageview'),
    path(REPORT_SUB_URL + 'dashboard/', reports__dashboard_report, name='dashboard-report'),
    path(REPORT_SUB_URL + 'dashboard/<report_type>/', reports__dashboard_report_type, name='dashboard-report-type'),
    path(REPORT_SUB_URL + 'members/<members_type>/', reports__members_report_type, name='members-report-type'),
]
from rest_framework import serializers
from django.contrib.auth.models import User
from django.db.models import Q
from django.conf import settings

from api.models import PageView, Lesson
from api.serializers import ProfileSerializer
from api.lessons.serializers import LessonSerializer
from api.golf_swings.serializers import GolfSwingPaymentLogSerializer, GolfSwingTokenTypeSerializer, GolfSwingPaymentItemSerializer
from golf_swings.models import GolfSwingToken, GolfSwingPaymentLog, GolfSwing, GolfSwingPaymentItem

class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer()
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email', 'profile', 'is_active', 'full_name'] 

    def get_full_name(self, obj):
        return '%s %s' % (obj.first_name, obj.last_name)
    
class RevenuesListField(serializers.ListField):
    token_type = serializers.IntegerField(read_only=True)
    count = serializers.IntegerField(read_only=True)

class NumberOfLessonsGivenSerializer(serializers.ModelSerializer):
    revenues = RevenuesListField(read_only=True)
    revenue = serializers.IntegerField(read_only=True)
    lessons = serializers.IntegerField(read_only=True)
    students = serializers.IntegerField(read_only=True)
    type = serializers.CharField(read_only=True)
    _classes = serializers.CharField(read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'revenues', 'revenue', 'type', '_classes', 'lessons', 'students'] 

class PageViewSerializer(serializers.ModelSerializer):
    user_obj = UserSerializer(source='user',required=False)

    class Meta:
        model = PageView
        fields = ['id', 'user', 'user_obj', 'path_name', 'created_at']
    
    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False
    
    def create(self, validated_data):
        try:
            current_user = self._current_user()
            model = PageView.objects.create(user=current_user, **validated_data)
            
            return model
        except:
            return serializers.ValidationError("Error")
        return '%s %s' % (obj.first_name, obj.last_name)

class PageViewReportSerializer(serializers.ModelSerializer):
    count = serializers.IntegerField(read_only=True)

    class Meta:
        model = PageView
        fields = ['id', 'path_name', 'created_at', 'count']
    
class GolfSwingTokenReportSerializer(serializers.ModelSerializer):
    token_type_obj = GolfSwingTokenTypeSerializer(source='token_type', required=False)
    payment_obj = GolfSwingPaymentLogSerializer(source='payment', required=False)
    user_obj = UserSerializer(source='user', required=False)
    _classes = serializers.CharField(read_only=True)
    type = serializers.CharField(read_only=True)
    total = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = GolfSwingToken
        fields = [
            'id', 'user', 'user_obj', 'payment', 'payment_obj', 
            'token_type', 'token_type_obj', 'valid_till', 'used', 
            'created_at', 'updated_at', 
            '_classes', 'type', 'total'
        ]

class GolfSwingPaymentLogReportSerializer(serializers.ModelSerializer):
    user_obj = UserSerializer(source='user', required=False)
    payment_type_obj = GolfSwingPaymentItemSerializer(source='payment_type', required=False)
    started_at = serializers.DateTimeField(required=False)
    paid_at = serializers.DateTimeField(required=False)
    type = serializers.CharField(read_only=True)
    total = serializers.FloatField(read_only=True)
    _classes = serializers.CharField(read_only=True)

    class Meta:
        model = GolfSwingPaymentLog
        fields = '__all__'
        
class NewLessonsReportDashboardSerializer(serializers.ModelSerializer):
    coach_first_name = serializers.CharField(read_only=True)
    coach_last_name = serializers.CharField(read_only=True)
    created_at = serializers.CharField(read_only=True)
    member_first_name = serializers.CharField(read_only=True)
    member_last_name = serializers.CharField(read_only=True)
    token_type_name = serializers.CharField(read_only=True)
    
    class Meta:
        model = Lesson
        fields = [
            'id', 'coach_first_name', 
            'coach_last_name', 'created_at', 'member_first_name', 
            'member_last_name', 'token_type_name'
        ] 
        
class LessonOfCoachSerializer(serializers.ModelSerializer):
    created_at = serializers.CharField(read_only=True)
    member = UserSerializer(source='user', required=False)
    coach = UserSerializer(source='created_by', required=False)
    lesson = LessonSerializer(source='content_object', read_only=True)
    
    class Meta:
        model = Lesson
        fields = [
            'id', 'created_at', 'member', 'coach', 'lesson'
        ] 
        
class MembershipPurchasesReportDashboardSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(read_only=True)
    user__first_name = serializers.CharField(read_only=True)
    user__last_name = serializers.CharField(read_only=True)
    payment_type__name = serializers.CharField(read_only=True)
    payment_type__price = serializers.FloatField(read_only=True)
    payment_type__type = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = GolfSwingPaymentLog
        fields = '__all__'
        # fields = [
        #     'id', 'user__first_name', 'user__last_name', 'payment_type',
        #     'payment_type__name', 'paypal_log', 'paid_at', 'payment_type__price', 'payment_type__type',
        # ] 
        
class TokenPurchasesReportDashboardSerializer(serializers.ModelSerializer):
    user__first_name = serializers.CharField(read_only=True)
    user__last_name = serializers.CharField(read_only=True)
    payment__payment_type = serializers.IntegerField(read_only=True)
    payment__payment_type__name = serializers.CharField(read_only=True)
    payment__paid_at = serializers.CharField(read_only=True)
    payment__payment_type__price = serializers.FloatField(read_only=True)
    payment__payment_type__type = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = GolfSwingToken
        fields = [
            'id', 'user__first_name', 'user__last_name', 'payment__payment_type', 'used',
            'payment__payment_type__name', 'payment__paid_at', 'payment__payment_type__price', 'payment__payment_type__type',
        ] 
        
class UserReportDashboardSerializer(serializers.ModelSerializer):
    last_swing_uploaded = serializers.SerializerMethodField()
    membership_token_log = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'first_name', 'last_name', 'email', 'date_joined', 'last_swing_uploaded', 'membership_token_log'
        ] 

    def get_last_swing_uploaded(self, obj):
        # last_swing_uploaded = obj.user_golf_swing.filter(
        #     Q(status__in=[GolfSwing.DRAFT_TYPE, GolfSwing.SUBMITTED_TYPE])
        # )
        last_swing_uploaded = obj.user_golf_swing.all()
        last_swing_uploaded= last_swing_uploaded .values('id', 'date', 'status', 'description', 'created_at', 'updated_at').last()
        return last_swing_uploaded
    
    def get_membership_token_log(self, obj):
        golf_swing_payment_log = obj.user_payment_log_golf_swing.filter(
            Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE),
            Q(user__groups__name__in=[settings.GROUP_NAME['MEMBER']]),
        ).last()
        if golf_swing_payment_log is None:
            return None
        return GolfSwingPaymentLogSerializer(golf_swing_payment_log).data
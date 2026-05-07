from rest_framework import serializers
from django.conf import settings
from django.contrib.auth.models import User
from django.db.models import Q, F

from api.models import StudentsOfCoach, LessonsOfStudent
from golf_swings.models import GolfSwing, GolfSwingPaymentItem
from api.lessons.serializers import LessonSerializer
from api.serializers import ProfileSerializer
from api.golf_swings.serializers import GolfSwingPaymentLogSerializer


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer()
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email', 'profile', 'is_active', 'full_name'] 
        
    def get_full_name(self, obj):
        return '%s %s' % (obj.first_name, obj.last_name)

class MyStudentSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer()
    membership_token_log = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email', 'profile', 'is_active', 'membership_token_log'] 

    def get_membership_token_log(self, obj):
        golf_swing_payment_log = obj.user_payment_log_golf_swing.filter(
            Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE),
            Q(user__groups__name__in=[settings.GROUP_NAME['MEMBER']]),
        ).last()
        if golf_swing_payment_log is None:
            return None
        return GolfSwingPaymentLogSerializer(golf_swing_payment_log).data
    
class StudentSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer()
    coachs = serializers.SerializerMethodField()
    groups = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email', 'profile', 'is_active', 'coachs', 'groups'] 

    def get_coachs(self, obj):
        coachs = obj.member_students_of_coach.all()
        coachs = coachs.annotate(
            first_name=F('coach__first_name'), 
            last_name=F('coach__last_name'),
            email=F('coach__email'),
        )
        coachs = coachs.values('id', 'coach', 'first_name', 'last_name', 'email')
        coachs = coachs.distinct()
        return coachs
    
    def get_groups(self, obj):
        return obj.groups.values_list('name', flat = True)

class AllStudentSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer()
    coachs = serializers.SerializerMethodField()
    groups = serializers.SerializerMethodField()
    membership_token_log = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email', 'profile', 'is_active', 'coachs', 'groups', 'membership_token_log'] 

    def get_membership_token_log(self, obj):
        golf_swing_payment_log = obj.user_payment_log_golf_swing.filter(
            Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE),
            Q(user__groups__name__in=[settings.GROUP_NAME['MEMBER']]),
        ).last()
        if golf_swing_payment_log is None:
            return None
        return GolfSwingPaymentLogSerializer(golf_swing_payment_log).data

    def get_coachs(self, obj):
        coachs = obj.member_students_of_coach.all()
        coachs = coachs.annotate(
            first_name=F('coach__first_name'), 
            last_name=F('coach__last_name'),
            email=F('coach__email'),
        ).distinct('')
        coachs = coachs.values('id', 'coach', 'first_name', 'last_name', 'email')
        coachs = coachs.distinct('coach')
        return coachs
    
    def get_groups(self, obj):
        return obj.groups.values_list('name', flat = True)

# =========================
# StudentsOfCoach 
# =========================

class StudentsOfCoachSerializer(serializers.ModelSerializer):
    coach = serializers.PrimaryKeyRelatedField(read_only=True)
    member = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    coach_obj = UserSerializer(source='coach', required=False)
    member_obj = MyStudentSerializer(source='member', required=False)
    swings_count = serializers.SerializerMethodField()

    class Meta:
        model = StudentsOfCoach
        fields = ['id', 'coach', 'member', 'coach_obj', 'member_obj', 'created_at', 'swings_count']

    def get_swings_count(self, obj):
        return obj.member.user_golf_swing.filter(status__in=[GolfSwing.SUBMITTED_TYPE]).count()

    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False
    
    def create(self, validated_data):
        try:
            current_user = self._current_user()
            member = validated_data.get('member', None)
            student_of_coach = StudentsOfCoach.objects.filter(coach=current_user, member=member).last()
            if student_of_coach is None:
                student_of_coach = StudentsOfCoach.objects.create(coach=current_user, **validated_data)
            return student_of_coach
        except:
            return serializers.ValidationError("Can Not Save!")


# =========================
# LessonsOfStudent 
# =========================

class LessonsOfStudentSerializer(serializers.ModelSerializer):
    students_of_coach_obj = StudentsOfCoachSerializer(source='students_of_coach',required=False)
    lesson_obj = LessonSerializer(source='lesson',required=False)

    class Meta:
        model = LessonsOfStudent
        fields = ['id', 'students_of_coach', 'lesson', 'created_at', 'students_of_coach_obj', 'lesson_obj']

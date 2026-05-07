from django.utils.timezone import now, timedelta
from rest_framework import serializers
from django.contrib.auth.models import User

from api.models import PracticeMembership, LessonMembership, PaymentLog, Profile

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email'] 

class PracticeMembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = PracticeMembership
        fields = '__all__'

class LessonMembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonMembership
        fields = '__all__'

class PaymentLogSerializer(serializers.ModelSerializer):
    practice_membership = PracticeMembershipSerializer(source='practice_membership_id', required=False)
    lesson_membership = LessonMembershipSerializer(source='lesson_membership_id', required=False)
    created_by = UserSerializer(source='user_id', required=False)
    started_at = serializers.DateTimeField(required=False)
    ended_at = serializers.DateTimeField(required=False)
    paid_at = serializers.DateTimeField(required=False)

    class Meta:
        model = PaymentLog
        fields = [
          "id",
          "practice_membership_id",
          "lesson_membership_id",
          "started_at",
          "ended_at",
          "created_at",
          "updated_at",
          "paid_at",
          "paid",
          "paypal_log",
          "paypal_log_status",
          "practice_membership",
          "lesson_membership",
          "created_by",
        ]

    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False
    
    def create(self, validated_data):
        try:
            current_user = self._current_user()
            paymentLog = PaymentLog.objects.create(user_id=current_user, **validated_data)
            if(paymentLog.paid == True):
                try:
                    number_of_days = 0
                    profile = Profile.objects.get(user=current_user)
                    if "lesson_membership_id" in validated_data:
                        profile.payment_log_lesson = paymentLog
                        number_of_days = paymentLog.lesson_membership_id.number_of_days
                    elif "practice_membership_id" in validated_data:
                        profile.payment_log_practice = paymentLog
                        number_of_days = paymentLog.practice_membership_id.number_of_days

                    # add free expiration date
                    free_expiration_date = now() + timedelta(number_of_days)
                    profile.free_expiration_date = free_expiration_date
                    profile.save()
                except:
                    return serializers.ValidationError("Error")
            return paymentLog
            # return PaymentLog.objects.create(user_id=current_user, **validated_data)
        except:
            return serializers.ValidationError("Error")
        return serializers.ValidationError("Server error")

    # def update(self, instance, validated_data):
    #     request = self.context.get('request', None)
    #     if request:
    #         instance.user_id = request.user
    #     instance.save()
    #     return instance
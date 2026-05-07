from rest_framework import serializers
from django.contrib.auth.models import User

from api.models import PaymentLogVideoCourse, VideoCoursePrice, CategoryCourse

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email'] 

class VideoCoursePriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = VideoCoursePrice
        exclude = ('price_off', )
        # fields = '__all__'

class CategoryCourseVideoSerializer(serializers.ModelSerializer):    
    class Meta:
        model = CategoryCourse
        fields = '__all__'

class PaymentLogVideoCourseSerializer(serializers.ModelSerializer):
    video_course_price_detail = VideoCoursePriceSerializer(source='video_course_price', required=False)
    started_at = serializers.DateTimeField(required=False)
    paid_at = serializers.DateTimeField(required=False)
    created_by = UserSerializer(source='user', required=False)
    category_course_detail = CategoryCourseVideoSerializer(source='category_course', required=False)
    
    class Meta:
        model = PaymentLogVideoCourse
        fields = [
            "id",
            'video_course_price',
            "started_at",
            "created_at",
            "updated_at",
            "paid_at",
            "paid",
            "paypal_log",
            "paypal_log_status",
            "video_course_price_detail",
            "created_by",
            "category_course",
            "category_course_detail",
        ]
    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False
    
    def create(self, validated_data):
        try:
            video_course_price_id = validated_data['video_course_price']
            category_course_id = validated_data['category_course']
            current_user = self._current_user()
            queryset =  PaymentLogVideoCourse.objects.filter(user=current_user, video_course_price__isnull=False, category_course__isnull=True)
            if len(queryset) == 0:
                paymentLog = PaymentLogVideoCourse.objects.create(user=current_user, **validated_data)
            elif category_course_id is not None:
                queryset =  PaymentLogVideoCourse.objects.filter(user=current_user, video_course_price__isnull=True, category_course_id=category_course_id)
                if len(queryset) == 0:
                    paymentLog = PaymentLogVideoCourse.objects.create(user=current_user, **validated_data)            
            return paymentLog
        except Exception as e:
            print("Exception Create Payment Log Course video: ", e)
            pass
        return serializers.ValidationError("Server error")

    # def create(self, validated_data):
    #     try:
    #         current_user = self._current_user()
    #         queryset =  PaymentLogVideoCourse.objects.filter(user=current_user)
    #         if len(queryset) == 0:
    #             paymentLog = PaymentLogVideoCourse.objects.create(user=current_user, **validated_data)
    #         else:
    #             paymentLog = queryset.first()
    #             paymentLog.video_course_price = validated_data['video_course_price']
    #             paymentLog.started_at = validated_data['started_at']
    #             paymentLog.paid_at = validated_data['paid_at']          
    #             paymentLog.paid = validated_data['paid']
    #             paymentLog.paypal_log = validated_data['paypal_log']
    #             paymentLog.paypal_log_status = validated_data['paypal_log_status'],
    #             paymentLog.category_course = validated_data['category_course']
    #             paymentLog.save()
    #         return paymentLog
    #     except Exception as e:
    #         print("Exception Create Payment Log Course video: ", e)
    #         pass
    #     return serializers.ValidationError("Server error")
    

class PaymentLogVideoCourseSimpleSerializer(serializers.ModelSerializer):
    video_course_price = VideoCoursePriceSerializer()
    category_course = CategoryCourseVideoSerializer()
    class Meta:
        model = PaymentLogVideoCourse
        fields = [
            "id",
            'video_course_price',
            "started_at",
            "created_at",
            "updated_at",
            "paid_at",
            "paid",
            "user",
            "category_course",
        ]
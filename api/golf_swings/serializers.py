import json
from django.utils.timezone import now, timedelta
from django.db.models import Q
from rest_framework import serializers
from django.contrib.auth.models import User
from dateutil.relativedelta import relativedelta
from datetime import datetime

from golf_swings.models import *
from api.models import LessonGolfSwing, Lesson
from lib.stripe import upcoming_invoice, retrieve_invoice

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email'] 

class GolfSwingTokenTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = GolfSwingTokenType
        fields = '__all__'

class GolfSwingPaymentItemListSerializer(serializers.ModelSerializer):
    class Meta:
        model = GolfSwingPaymentItem
        fields = ['id', 'name', 'type', 'price', 'description', 'paypal_plan_id', 'text_color', 'icon', 'is_best_value']

class GolfSwingPaymentItemTokenSerializer(serializers.ModelSerializer):
    token_type = GolfSwingTokenTypeSerializer()
    payment_item = GolfSwingPaymentItemListSerializer()
    
    class Meta:
        model = GolfSwingPaymentItemToken
        fields = ['payment_item', 'token_type', 'number_of_token', 'valid_in']

class ChoiceField(serializers.ChoiceField):
    
    def to_representation(self, obj):
        if obj == '' and self.allow_blank:
            return obj
        return self._choices[obj]

    def to_internal_value(self, data):
        # To support inserts with the value
        if data == '' and self.allow_blank:
            return ''

        for key, val in self._choices.items():
            if val == data:
                return key
        self.fail('invalid_choice', input=data)

class GolfSwingPaymentItemSerializer(serializers.ModelSerializer):
    payment_item_tokens = GolfSwingPaymentItemTokenSerializer(source='payment_item_token_item', many=True)
    class Meta:
        model = GolfSwingPaymentItem
        fields = ['id', 'name', 'type', 'price', 'description', 'paypal_plan_id', 'paypal_plan_for_first_time_id', 'text_color', 'icon', 'payment_item_tokens', 'is_best_value']

class GolfSwingPaymentLogSerializer(serializers.ModelSerializer):
    user_obj = UserSerializer(source='user', required=False)
    payment_type_obj = GolfSwingPaymentItemSerializer(source='payment_type', required=False)
    started_at = serializers.DateTimeField(required=False)
    paid_at = serializers.DateTimeField(required=False)

    class Meta:
        model = GolfSwingPaymentLog
        fields = '__all__'
    
    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False
    
    def create(self, validated_data):
        try:
            
            current_user = self._current_user()
            check_user_membership_first_time = GolfSwingPaymentLog.get_membership_logs(current_user).count()

            # ===========
            # cancel old subscription if type is MEMBERSHIP_TYPE
            # ===========
            payment_type = validated_data['payment_type'].type
            if validated_data['paid_at']:
                if payment_type == GolfSwingPaymentItem.MEMBERSHIP_TYPE:
                    golf_swing_payment_logs = GolfSwingPaymentLog.objects.filter(
                            Q(user=current_user) & 
                            Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) 
                        )
                    if len(golf_swing_payment_logs) > 0:
                        for payment_log in golf_swing_payment_logs:
                            # remove all token not used monthly sub
                            GolfSwingToken.objects.filter(payment=payment_log, used=False).update(used=True) # Update lesson online used 

            # =======
            # SAVE payment log
            # =======
            paymentLog = GolfSwingPaymentLog.objects.create(user=current_user, **validated_data)
            if paymentLog.paid_at:
                  
                  
                if payment_type == GolfSwingPaymentItem.MEMBERSHIP_TYPE and paymentLog.started_at:
                    # add last_time_billing
                    paymentLog.last_time_billing = paymentLog.paid_at
                    paymentLog.save()
                    
                    # add next_time_billing
                    stripe_customer_id = paymentLog.user.profile.stripe_customer_id
                    stripe_log = json.loads(paymentLog.paypal_log)
                    
                    subscription_id = stripe_log.get('id')
                    if subscription_id and stripe_customer_id:
                        _upcoming_invoice = upcoming_invoice(stripe_customer_id, subscription_id)
                        next_time_billing = datetime.fromtimestamp(_upcoming_invoice['created'])
                        # Update next_time_billing
                        paymentLog.next_time_billing = next_time_billing
                        paymentLog.save()
                    
                    
                    # Save GolfSwingPaymentLogItem
                    latest_invoice = stripe_log.get('latest_invoice')
                    if latest_invoice:
                        _retrieve_invoice = retrieve_invoice(latest_invoice)
                        if _retrieve_invoice:
                            GolfSwingPaymentLogItem.objects.create(
                                payment_log=paymentLog,
                                paid_at=datetime.fromtimestamp(_retrieve_invoice['created']),
                                log_data=json.dumps(_retrieve_invoice)
                            )

                try:
                    payment_item_type = paymentLog.payment_type.type

                    # ==========
                    # ADD Lesson online token
                    # ==========
                    # get all number_of_token of payment item
                    
                    # ==========
                    # filter all payment item
                    # ==========
                    _payment_item_token_item = paymentLog.payment_type.payment_item_token_item.all()
                    if check_user_membership_first_time > 0:
                        _payment_item_token_item = _payment_item_token_item.filter(token_type__add_only_first_time=False) ## Filter remove token with type first time if user membership is second time
                    # ==========
                    
                    for payment_item_token in _payment_item_token_item:
                        token = payment_item_token.number_of_token
                        token_valid_in = payment_item_token.valid_in
                        
                        # === ADD MORE & DAYS FOR TRY FIST TIME
                        # if check_user_membership_first_time == 0 and payment_item_token.token_type.add_only_first_time == False:
                        #     token_valid_in = token_valid_in + 7 ## Add more valid 7 day if is first time
                        # === ADD MORE & DAYS FOR TRY FIST TIME
                        
                        token_type = payment_item_token.token_type
                        if token is not None and token > 0:
                            if payment_item_type == GolfSwingPaymentItem.ON_DEMAND_TYPE and paymentLog.payment_type_total_token:
                                token = paymentLog.payment_type_total_token
                            valid_till = now() + timedelta(days=token_valid_in)
                            for i in range(token):
                                GolfSwingToken.objects.create(
                                    user=current_user, 
                                    payment=paymentLog, 
                                    valid_till=valid_till,
                                    token_type=token_type
                                )
                except:
                    return serializers.ValidationError("Error")
            return paymentLog
        except:
            return serializers.ValidationError("Error")
    
    def update(self, instance, validated_data):
        instance.ended_at = validated_data.get('ended_at', instance.ended_at)
        instance.save()
        try:
            current_user = self._current_user()
            # Remove demo token
            GolfSwingToken.objects.filter(user=current_user, token_type__add_only_first_time=True, used=False).update(used=True)
        except:
            pass
        
        # if cancelled membership remove all token 
        if 'ended_at' in validated_data:
            GolfSwingToken.objects.filter(payment=instance, used=False).update(used=True) # Update lesson online used 
        
        return instance

class GolfSwingPaymentLogItemSerializer(serializers.ModelSerializer):
    payment_log_obj = GolfSwingPaymentLogSerializer(source='payment_log', required=False)
    
    class Meta:
        model = GolfSwingPaymentLogItem
        fields = '__all__'

class GolfSwingTokenSerializer(serializers.ModelSerializer):
    token_type_obj = GolfSwingTokenTypeSerializer(source='token_type', required=False)
    class Meta:
        model = GolfSwingToken
        fields = ['id', 'user', 'payment', 'token_type', 'token_type_obj', 'valid_till', 'used', 'created_at', 'updated_at']

class GolfSwingVideoSerializer(serializers.ModelSerializer):
    class Meta:
        model = GolfSwingVideo
        fields = ['id', 'video', 'video_thumb', 'name', 'type']

class GolfSwingSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    # status = ChoiceField(choices=GolfSwing.STATUS, required=False, initial=GolfSwing.DRAFT_TYPE)
    swings = GolfSwingVideoSerializer(source='golf_swing_video', many=True, required=False)
    # lesson_golf_swing = serializers.SlugRelatedField(many=True, read_only=True, slug_field='slug')
    lesson_golf_swing = serializers.SerializerMethodField()
    student_of_coach = serializers.SerializerMethodField()

    class Meta:
        model = GolfSwing
        fields = ['id', 'user', 'date', 'status', 'description', 'created_at', 'updated_at', 'swings', 'lesson_golf_swing', 'student_of_coach'] 
        extra_kwargs = {'swing': {}} 

    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False

    def get_lesson_golf_swing(self, obj):
        qs = obj.lesson_golf_swing_golf_swing.all().order_by('-pk')
        if qs:
            return [lesson_golf_swing_golf_swing.lesson.slug for lesson_golf_swing_golf_swing in qs]
        return None

    def get_student_of_coach(self, obj):
        try:
            current_user = self._current_user()
            qs = current_user.coach_students_of_coach.filter(member=obj.user).first()
            if qs:
                return qs.id
            return None
        except:
            return None

    def create(self, validated_data):
        try:
            current_user = self._current_user()
            model = GolfSwing.objects.create(user=current_user, **validated_data)
            
            # upload video
            _swing__face_on = self._kwargs['data'].get('swing__face_on') # Upload video
            if _swing__face_on:
                GolfSwingVideo.objects.create(video=_swing__face_on, name=_swing__face_on.name, type=GolfSwingVideo.FACE_ON_TYPE, golf_swing=model)
            _swing__down_the_line = self._kwargs['data'].get('swing__down_the_line') # Upload video
            if _swing__down_the_line:
                GolfSwingVideo.objects.create(video=_swing__down_the_line, name=_swing__down_the_line.name, type=GolfSwingVideo.DOWN_THE_LINE_TYPE, golf_swing=model)
            
            return model
        except:
            return serializers.ValidationError("Error")
    
    def update(self, instance, validated_data):
        instance.date = validated_data.get('date', instance.date)
        instance.description = validated_data.get('description', instance.description)
        instance.status = validated_data.get('status', instance.status)
        instance.save()
        _swing__face_on = self._kwargs['data'].get('swing__face_on') # Upload video
        if _swing__face_on:
            GolfSwingVideo.objects.create(video=_swing__face_on, name=_swing__face_on.name, type=GolfSwingVideo.FACE_ON_TYPE, golf_swing=instance)
        _swing__down_the_line = self._kwargs['data'].get('swing__down_the_line') # Upload video
        if _swing__down_the_line:
            GolfSwingVideo.objects.create(video=_swing__down_the_line, name=_swing__down_the_line.name, type=GolfSwingVideo.DOWN_THE_LINE_TYPE, golf_swing=instance)
        return instance

class LessonGolfSwingSerializer(serializers.ModelSerializer):
    golf_swing_obj = GolfSwingSerializer(source='golf_swing', required=False)

    class Meta:
        model = LessonGolfSwing
        fields = ['id', 'lesson', 'golf_swing', 'created_at', 'updated_at', 'golf_swing_obj']


class LessonListSerializer(serializers.ModelSerializer):

    class Meta:
        model = Lesson
        fields = ['id', 'title', 'subtitle', 'slug', 'created_at', 'updated_at'] 


class GolfSwingTokenLogGenericDataObjectRelatedField(serializers.RelatedField):
    def to_representation(self, value):
        if isinstance(value, Lesson):
            serializer = LessonListSerializer(value)
        elif isinstance(value, GolfSwing):
            serializer = GolfSwingSerializer(value)
        else:
            raise Exception('Unexpected type of tagged object')
        return serializer.data

class GolfSwingTokenLogSerializer(serializers.ModelSerializer):
    user = UserSerializer(required=False)
    created_by = UserSerializer(required=False)
    token = GolfSwingTokenSerializer(required=False)
    token_type = GolfSwingTokenTypeSerializer(required=False)
    generic_data = GolfSwingTokenLogGenericDataObjectRelatedField(source='content_object', read_only=True)

    class Meta:
        model = GolfSwingTokenLog
        fields = ['user', 'token_type', 'token', 'created_by', 'created_at', 'updated_at', 'generic_data'] 
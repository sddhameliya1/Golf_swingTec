from django.utils.timezone import now
from django.db.models import Q
from rest_framework import serializers
from django.contrib.auth.models import User
import datetime
from django.conf import settings

from api.models import *
from api.zapply_lib import send_email_via_zapply
from api.golf_swings.serializers import GolfSwingSerializer, LessonGolfSwingSerializer, GolfSwingTokenLogSerializer
from golf_swings.models import GolfSwing, GolfSwingTokenType, GolfSwingToken, GolfSwingTokenLog 
from focus_zone.models import FocusZoneVideo
from api.focus_zone.serializers import FocusZoneVideoSerializer, FocusZoneSerializer

class StringListField(serializers.ListField): # get from http://www.django-rest-framework.org/api-guide/fields/#listfield
    child = serializers.CharField()

    def to_representation(self, data):
        return data and data.values_list('name', flat=True)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email'] 


class ImageLibrarySerializer(serializers.ModelSerializer):
    created_by = UserSerializer(source='user_id', required=False)
    title = serializers.CharField(allow_blank=False, required=False)
    image = serializers.ImageField(required=False)
    image_refresh_url = serializers.SerializerMethodField()
    students_of_coach = serializers.PrimaryKeyRelatedField(queryset=StudentsOfCoach.objects.all(), required=False)

    class Meta:
        model = ImageLibrary
        fields = ['id', 'title', 'image', 'created_by', 'image_refresh_url', 'students_of_coach']

    def get_image_refresh_url(self, data):
        request = self.context.get('request')
        photo_url = data.image.url + '?request_at=' + datetime.datetime.now().strftime('%s')
        try:
            return request.build_absolute_uri(photo_url)
        except:
            return photo_url
  
    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False

    def create(self, validated_data):
        try:
            current_user = self._current_user()
            user_id = current_user
            if 'students_of_coach' in validated_data:
                user_id = validated_data['students_of_coach'].member
                del validated_data['students_of_coach']

            return ImageLibrary.objects.create(user_id=user_id, **validated_data)
        except:
            return serializers.ValidationError("Error")



# =========================
# LESON 
# =========================

class LessonCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonCategory
        fields = ['id', 'name', 'description', 'slug'] 

class LessonsFocusZoneVideoSerializer(serializers.ModelSerializer):
    focus_zone_video_obj = FocusZoneVideoSerializer(source='focus_zone_video', required=False)
    
    class Meta:
        model = LessonsFocusZoneVideo
        fields = ['id', 'lesson', 'focus_zone_video', 'created_at', 'focus_zone_video_obj'] 


class LessonListSerializer(serializers.ModelSerializer):
    lesson_category = LessonCategorySerializer(source='lesson_category_id', required=False)
    created_by = UserSerializer(source='user_id', required=False)
    is_display = serializers.BooleanField(required=False)
    tags = StringListField()

    class Meta:
        model = Lesson
        fields = ['id', 'lesson_category_id', 'lesson_category', 'title', 'subtitle', 'slug', 'tags', 'is_display', 'created_at', 'updated_at', 'published_at', 'created_by'] 


class LessonsOfStudentField(serializers.RelatedField):
    def to_representation(self, value):
        # return '%s %s' % (value.students_of_coach.member.first_name, value.students_of_coach.member.last_name)
        return {
            'students_of_coach': value.students_of_coach.id,
            'user_id': value.students_of_coach.member.id,
            'name': '%s %s' % (value.students_of_coach.member.first_name, value.students_of_coach.member.last_name)
        }

class LessonSerializer(serializers.ModelSerializer):
    lesson_category = LessonCategorySerializer(source='lesson_category_id', required=False)
    created_by = UserSerializer(source='user_id', required=False)
    students_of_coach = serializers.IntegerField(required=False)
    slug = serializers.CharField(required=False)
    subtitle = serializers.CharField(required=False)
    title = serializers.CharField(required=True)
    is_display = serializers.BooleanField(required=False)
    lesson_with_lessons_of_student = LessonsOfStudentField(queryset=LessonsOfStudent.objects.all(), many=True, required=False)
    tags = StringListField(required=False)
    golf_swing = serializers.PrimaryKeyRelatedField(queryset=GolfSwing.objects.all(), required=False)
    lesson_credit_charge = serializers.PrimaryKeyRelatedField(queryset=GolfSwingTokenType.objects.all(), required=False)
    focus_zone_video = serializers.PrimaryKeyRelatedField(queryset=FocusZoneVideo.objects.all(), required=False, many=True)
    focus_zone_videos = serializers.SerializerMethodField()
    lesson_golf_swing = serializers.SerializerMethodField()
    golf_swing_token_logs = serializers.SerializerMethodField()
    focus_zone_obj = FocusZoneSerializer(source='focus_zone', required=False)

    def get_focus_zone_videos(self, obj):
        qs = obj.lesson_of_lessons_focus_zone_video.all()
        return LessonsFocusZoneVideoSerializer(qs, many=True, required=False).data
    
    def get_golf_swing_token_logs(self, obj):
        qs = obj.golf_swing_token_logs.all()
        return GolfSwingTokenLogSerializer(qs, many=True, required=False).data

    def get_lesson_golf_swing(self, obj):
        qs = obj.lesson_golf_swing_lesson.first()
        if qs:
            return LessonGolfSwingSerializer(qs, many=False, required=False).data
        return None

    class Meta:
        model = Lesson
        fields = [
            'id', 'lesson_category_id', 
            'lesson_category', 'title', 
            'subtitle', 'body', 'slug', 'tags', 
            'is_display', 'created_at', 'updated_at', 
            'published_at', 'created_by', 'students_of_coach', 
            'lesson_with_lessons_of_student', 
            'golf_swing', 
            'lesson_golf_swing', 
            'lesson_credit_charge',
            'golf_swing_token_logs',
            'focus_zone_video', 'focus_zone_videos', 'focus_zone','focus_zone_obj'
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
            model = Lesson.objects.create(
                user_id=current_user,
                lesson_category_id=validated_data['lesson_category_id'],
                title=validated_data['title'],
                # subtitle=validated_data['subtitle'],
                # slug=validated_data['slug'],
                body=validated_data['body'],
                is_display=validated_data['is_display'],
                published_at=validated_data['published_at'],
            )

            if model.tags:
                model.tags.add(*validated_data['tags'])
            model.save()

            if 'golf_swing' in validated_data: # set golf swing status is evaluate
                golf_swing=validated_data['golf_swing']
                if golf_swing.status == GolfSwing.SUBMITTED_TYPE:
                    try:
                        golf_swing.status = GolfSwing.EVALUATED_TYPE
                        golf_swing.save()
                        LessonGolfSwing.objects.create(
                            lesson=model,
                            golf_swing=golf_swing
                        )
                        # when the lesson is pulbished - send an email to student that the swing had been evaluated.
                        # send mail to student
                    except:
                        pass
            
            if 'focus_zone' in validated_data:
                model.focus_zone = validated_data['focus_zone']
                model.save()
            
            if 'focus_zone_video' in validated_data and len(validated_data['focus_zone_video']) > 0:
                focus_zone_video = validated_data['focus_zone_video']
                for video in focus_zone_video:
                    LessonsFocusZoneVideo.objects.create(
                        lesson=model,
                        focus_zone_video=video
                    )
                    
            if 'students_of_coach' in validated_data:
                students_of_coach = validated_data['students_of_coach']
                try:
                    # check relation member and coach
                    studentOfCoach = StudentsOfCoach.objects.get(pk=students_of_coach, coach=current_user)
                    # add lesson of coach to member
                    lessonOfStudent = LessonsOfStudent.objects.create(
                        students_of_coach=studentOfCoach,
                        lesson=model
                    )
                    # send mail lesson announce 
                    send_data = {
                        "id": studentOfCoach.member.profile.token_lead,
                        "template": "lesson-announce",
                        "coach_first_name": current_user.first_name,
                        "member_section_url": "{frontend_url}/{slug}".format(frontend_url=settings.FRONTEND_SITE_URL_LESSON_MANAGE_VIEW_URL, slug=model.slug)
                    }
                    send_mail_zapply = send_email_via_zapply(send_data)
                    print('===send_mail_zapply', send_mail_zapply)

                    # =======
                    # minus token when create lesson for student (COACH)
                    # =======
                    if 'lesson_credit_charge' in validated_data:
                        lesson_credit_charge = validated_data['lesson_credit_charge'] # GolfSwingTokenType object

                        # writing token log
                        _token_log = GolfSwingTokenLog.objects.create(
                            user=studentOfCoach.member,
                            token_type=lesson_credit_charge,
                            content_object=model,
                            created_by=current_user
                        )
                        
                        if lesson_credit_charge.is_free == False:
                            get_valid_token_of_member = GolfSwingToken.objects.filter(
                                Q(user=studentOfCoach.member) & 
                                Q(token_type=lesson_credit_charge) & 
                                Q(used=False) & 
                                Q(valid_till__gte=now())
                            ).first()
                            if get_valid_token_of_member:
                                get_valid_token_of_member.used = True
                                get_valid_token_of_member.save()
                                
                                # Update token log
                                _token_log.token = get_valid_token_of_member
                                _token_log.save()
                except :
                    pass

            return model
        except:
            return serializers.ValidationError("Error")

    def update(self, instance, validated_data):
        instance.lesson_category_id = validated_data.get('lesson_category_id', instance.lesson_category_id)
        instance.title = validated_data.get('title', instance.title)
        # instance.subtitle = validated_data.get('subtitle', instance.subtitle)
        # instance.slug = validated_data.get('slug', instance.slug)
        instance.body = validated_data.get('body', instance.body)
        instance.is_display = validated_data.get('is_display', instance.is_display)
        instance.published_at = validated_data.get('published_at', instance.published_at)
        instance.focus_zone = validated_data.get('focus_zone', instance.focus_zone)
        instance.tags.add(*validated_data['tags'])
        instance.save()
        
        if 'focus_zone_video' in validated_data:
            instance.lesson_of_lessons_focus_zone_video.all().delete() # delete old focus_zone_video
            if len(validated_data['focus_zone_video']) > 0: # add new focus_zone_video
                focus_zone_video = validated_data['focus_zone_video']
                for video in focus_zone_video:
                    LessonsFocusZoneVideo.objects.create(
                        lesson=instance,
                        focus_zone_video=video
                    )
        if 'students_of_coach' in validated_data:
            current_user = self._current_user()
            students_of_coach = validated_data['students_of_coach']
            try:
                # check relation member and coach
                studentOfCoach = StudentsOfCoach.objects.get(pk=students_of_coach, coach=current_user)

                # delete old LessonsOfStudent
                try:
                    oldLessonOfStudent = LessonsOfStudent.objects.filter(lesson=instance).delete()
                except:
                    pass
                # add new LessonsOfStudent
                lessonOfStudent = LessonsOfStudent.objects.create(
                    students_of_coach=studentOfCoach,
                    lesson=instance
                )
                
            except :
                pass
        return instance


# =========================
# ExerciseLibrary 
# =========================

class ExerciseLibraryListSerializer(serializers.ModelSerializer):
    created_by = UserSerializer(source='user', required=False)
    lesson_category_detail = LessonCategorySerializer(source='lesson_category', required=False)

    class Meta:
        model = ExerciseLibrary
        fields = ['id', 'user', 'lesson_category', 'lesson_category_detail', 'title', 'subtitle', 'slug', 'body', 'is_display', 'created_at', 'updated_at', 'created_by'] 

class ExerciseLibrarySerializer(serializers.ModelSerializer):
    created_by = UserSerializer(source='user', required=False)
    lesson_category_detail = LessonCategorySerializer(source='lesson_category', required=False)
    user = UserSerializer(required=False)
    title = serializers.CharField(required=True)
    is_display = serializers.BooleanField(required=False)

    class Meta:
        model = ExerciseLibrary
        fields = ['id', 'user', 'lesson_category', 'lesson_category_detail', 'title', 'subtitle', 'slug', 'body', 'is_display', 'created_at', 'updated_at', 'created_by'] 

    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False

    def create(self, validated_data):
        try:
            current_user = self._current_user()
            model = ExerciseLibrary.objects.create(
                user=current_user,
                lesson_category=validated_data['lesson_category'],
                title=validated_data['title'],
                body=validated_data['body'],
                is_display=True,
            )
            return model
        except:
            return serializers.ValidationError("Error")
        return serializers.ValidationError("Server error")

    def update(self, instance, validated_data):
        instance.lesson_category = validated_data.get('lesson_category', instance.lesson_category)
        instance.title = validated_data.get('title', instance.title)
        # instance.subtitle = validated_data.get('subtitle', instance.subtitle)
        instance.body = validated_data.get('body', instance.body)
        # instance.slug = validated_data.get('slug', instance.slug)
        # instance.is_display = validated_data.get('is_display', instance.is_display)
        instance.save()
        return instance



class ExerciseLibraryGroupbyCategorySerializer(serializers.ModelSerializer):
    # items = ExerciseLibraryListSerializer(source='use_exercise_library', many=True, read_only=True)
    items = serializers.SerializerMethodField()
    
    class Meta:
        model = LessonCategory
        fields = ['id', 'name', 'description', 'slug', 'items']
    
    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False
    
    def get_items(self, obj):
        try:
            current_user = self._current_user()
            queryset = ExerciseLibrary.objects.filter(
                Q(is_display=True), 
                Q(lesson_category=obj),
                (
                    Q(user=current_user) | 
                    Q(user__isnull=True) | 
                    Q(user__groups__name__in=[settings.GROUP_NAME['ADMIN']]) |
                    Q(user__is_staff=True) |
                    Q(user__is_superuser=True)
                )
            ).order_by('-created_at')
            if len(queryset) > 0:
                return ExerciseLibraryListSerializer(queryset, many=True).data
            return []
        except:
            return []

# =========================
# SevenStageSwing 
# =========================

class SevenStageSwingCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SevenStageSwingCategory
        fields = ['id', 'name', 'description', 'slug', 'order']

class SevenStageSwingLibraryListSerializer(serializers.ModelSerializer):
    seven_stage_swing_category_detail = SevenStageSwingCategorySerializer(source='seven_stage_swing_category', required=False)
    class Meta:
        model = SevenStageSwingLibrary
        fields = ['id', 'seven_stage_swing_category', 'title', 'subtitle', 'slug', 'body', 'is_display', 'created_at', 'updated_at', 'seven_stage_swing_category_detail'] 

class SevenStageSwingLibrarySerializer(serializers.ModelSerializer):
    seven_stage_swing_category_detail = SevenStageSwingCategorySerializer(source='seven_stage_swing_category', required=False)
    class Meta:
        model = SevenStageSwingLibrary
        fields = ['id', 'seven_stage_swing_category', 'title', 'subtitle', 'slug', 'body', 'is_display', 'created_at', 'updated_at', 'seven_stage_swing_category_detail']


class SevenStageSwingGroupbyCategorySerializer(serializers.ModelSerializer):
    items = SevenStageSwingLibraryListSerializer(source='seven_stage_swing_category_and_library', many=True, read_only=True)
    
    class Meta:
        model = SevenStageSwingCategory
        fields = ['id', 'name', 'description', 'slug', 'order', 'items']
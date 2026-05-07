from rest_framework import serializers
from django.contrib.auth.models import User

from api.models import CategoryCourse, VideoCourse, VideoCourseTracking
from api.lessons.serializers import UserSerializer

import pprint, json

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = "__all__"
class CategoryCourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoryCourse
        fields = "__all__"
        # fields = ['id', 'name', 'slug', 'image']

class VideoCourseListSerializer(serializers.ModelSerializer):
    class Meta:
        model = VideoCourse
        fields = ['id', 'title', 'description', 'slug', 'created_at', 'updated_at', 'path_thumb', 'path_video'] 


class VideoCourseTrackingSerializer(serializers.ModelSerializer):
    category_course_id = serializers.IntegerField(required=True)
    video_course_id = serializers.IntegerField(required=True)  
    # percent_watched = serializers.IntegerField(required=False)  
    class Meta:
        model = VideoCourseTracking
        fields = "__all__"
        extra_fields = ['category_course_id', 'video_course_id']    

    def save(self, request):
        try:
            category_course_id = self.validated_data['category_course_id'] 
            video_course_id = self.validated_data['video_course_id'] 
            current_user = request.user
            # print("VideoCourseTrackingSerializer_save_current_user:", current_user)
            trackFilter =  VideoCourseTracking.objects.filter(user=current_user, category_course_id=category_course_id, video_course_id=video_course_id)
            model = None
            if len(trackFilter) == 0:
                # print("VideoCourseTrackingSerializer_save_trackFilter:", category_course_id)
                model = VideoCourseTracking.objects.create(
                    user=current_user, category_course_id=category_course_id, video_course_id=video_course_id, is_watched=True, percent_watched=100)
            else:
                model = trackFilter.last()
                model.percent_watched = 100
                model.save()                    
            return model
        except Exception as error:
            print("VideoCourseTrackingSerializer_save_error: ", error)
            return None   

    def update(self, request):
        try:
            category_course_id = self.validated_data['category_course_id'] 
            video_course_id = self.validated_data['video_course_id'] 
            percent_watched = self.validated_data['percent_watched']
            current_user = request.user
            trackFilter =  VideoCourseTracking.objects.filter(user=current_user, category_course_id=category_course_id, video_course_id=video_course_id)
            model = None
            if len(trackFilter) == 0:
                # print("VideoCourseTrackingSerializer_save_trackFilter:", category_course_id)
                model = VideoCourseTracking.objects.create(
                    user=current_user, category_course_id=category_course_id, video_course_id=video_course_id, percent_watched=percent_watched)
            else:
                model = trackFilter.last()
                if model.percent_watched < percent_watched:
                    model.percent_watched = percent_watched
                    model.save()
            return model
        except Exception as error:
            print("VideoCourseTrackingSerializer_update_error: ", error)
            return None          
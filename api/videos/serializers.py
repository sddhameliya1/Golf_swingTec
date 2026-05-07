from rest_framework import serializers
from django.contrib.auth.models import User

from api.models import Category, Video, StudentsOfCoach
from api.lessons.serializers import UserSerializer

class StringListField(serializers.ListField): # get from http://www.django-rest-framework.org/api-guide/fields/#listfield
    child = serializers.CharField()

    def to_representation(self, data):
        # return ' '.join(data.values_list('name', flat=True)) # you change the representation style here.
        return data.values_list('name', flat=True)

class CategorySerializer(serializers.ModelSerializer):
    tags = StringListField()
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'slug', 'path_icon', 'tags']

class VideoListSerializer(serializers.ModelSerializer):
    tags = StringListField()
    class Meta:
        model = Video
        fields = ['id', 'title', 'description', 'slug', 'tags', 'is_display', 'created_at', 'updated_at', 'published_at', 'path_thumb', 'path_video'] 


class CategoryVideoSerializer(serializers.ModelSerializer):
    tags = StringListField()
    videos = VideoListSerializer(many=True, read_only=True)
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'slug', 'path_icon', 'tags', 'videos']

class VideoSerializer(serializers.ModelSerializer):
    tags = StringListField(required=False)
    categories = CategorySerializer(many=True, read_only=True)
    created_by = UserSerializer(read_only=True)
    title = serializers.CharField(allow_blank=False, required=False)
    students_of_coach = serializers.PrimaryKeyRelatedField(queryset=StudentsOfCoach.objects.all(), required=False)

    class Meta:
        model = Video
        fields = ['id', 'title', 'description', 'slug', 'tags', 'is_display', 'created_at', 'created_by', 'updated_at', 'published_at', 'path_thumb', 'path_video', 'categories', 'students_of_coach'] 

    # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False

    def create(self, validated_data):
        print("VideoSerializer_create: ")

        try:
            current_user = self._current_user()
            created_by = current_user
            if 'students_of_coach' in validated_data:
                created_by = validated_data['students_of_coach'].member
                del validated_data['students_of_coach']

            model = Video.objects.create(created_by=created_by, **validated_data)
            model.is_display = True
            model.save()
            return model
        except:
            return serializers.ValidationError("Error")
    
    def update(self, instance, validated_data):
        instance.title = validated_data.get('title', instance.title)
        instance.path_video = validated_data.get('path_video', instance.path_video)
        instance.save()
        return instance
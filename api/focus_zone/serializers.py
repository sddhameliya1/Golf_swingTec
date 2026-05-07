from rest_framework import serializers
from django.conf import settings
from django.contrib.auth.models import User
from django.db.models import Q, F

from focus_zone.models import *

class FocusZoneSubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = FocusZoneSubCategory
        fields = ['id', 'name', 'image', 'description']

class FocusZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = FocusZone
        fields = ['id', 'name', 'stage', 'image', 'description']

class VideoLibraryInfoSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = VideoLibrary
        fields = ['id', 'name', 'sort', 'image', 'description']

class FocusZoneVideoSerializer(serializers.ModelSerializer):
    video_library_obj = VideoLibraryInfoSerializer(source="video_library")
    sub_category_obj = FocusZoneSubCategorySerializer(source="sub_category")
    
    class Meta:
        model = FocusZoneVideo
        fields = '__all__'
        
class FocusZoneVideoLibrarySerializer(serializers.ModelSerializer):
    focus_zone_obj = FocusZoneSerializer(source="focus_zone")
    video_library_obj = VideoLibraryInfoSerializer(source="video_library")
    focus_zone_video_obj = FocusZoneVideoSerializer(source="focus_zone_video")
    
    class Meta:
        model = FocusZoneVideoLibrary
        fields = '__all__'

class FocusZoneSubCategoryWithVideoSerializer(serializers.ModelSerializer):
    videos = serializers.SerializerMethodField()
    
    class Meta:
        model = FocusZoneSubCategory
        fields = ['id', 'name', 'image', 'description', 'videos']
        
    def get_videos(self, obj):
        try:
            video_library = self.context.get("video_library", None)
            query = obj.sub_category_library_with_focus_zone_video.filter(
                Q(is_active=True)
            )
            if video_library is not None:
                query = query.filter(Q(video_library=video_library))
            query.distinct()
            return FocusZoneVideoSerializer(query, many=True).data
        except:
            return []

class VideoLibrarySerializer(serializers.ModelSerializer):
    sub_categories = serializers.SerializerMethodField()
    
    class Meta:
        model = VideoLibrary
        fields = ['id', 'name', 'sort', 'image', 'sub_categories']
    
    def get_sub_categories(self, obj):
        try:
            context = {'video_library': obj}
            return FocusZoneSubCategoryWithVideoSerializer(FocusZoneSubCategory.objects.all(), many=True, context=context).data
        except:
            return []
    
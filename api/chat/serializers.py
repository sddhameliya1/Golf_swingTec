from rest_framework import serializers
from django.contrib.auth.models import User

from api.models import ChatThread, Profile, Country, StudentsOfCoach

class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = ['id', 'name']

class ProfileSerializer(serializers.ModelSerializer):
    country = CountrySerializer(source='country_id', required=False)

    class Meta:
        model = Profile
        fields = [
            'country_id',
            'invited',
            'country',
            'state',
            'city',
            'address',
            'post_code',
            'birthday',
            'gender',
            'phone'
        ]


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer()
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email', 'profile', 'is_active', 'full_name'] 
        
    def get_full_name(self, obj):
        return '%s %s' % (obj.first_name, obj.last_name)


class ChatThreadDetailSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    class Meta:
        model = ChatThread
        fields = "__all__" 
        

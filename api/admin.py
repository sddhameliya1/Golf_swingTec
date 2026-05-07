
import json
from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as AuthUserAdmin
from api.models import *
# Register your models here.
from .zapply_lib import create_profile_via_zapply, update_profile_via_zapply, get_zappli_profile

admin.site.register(Country)
# class ProfileAdmin(admin.ModelAdmin):
#     list_display = ('user', 'invited', 'country_id', 'state', 'city', 'address', 'phone', 'stripe_customer_id')
#     search_fields = ['user_id__email', 'user_id__first_name', 'user_id__last_name',]
# admin.site.register(Profile, ProfileAdmin)
# admin.site.register(LessonMembership)
# admin.site.register(PracticeMembership)
# admin.site.register(PaymentLog)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
admin.site.register(Category, CategoryAdmin)

class VideoAdmin(admin.ModelAdmin):
    search_fields = ['title']
    list_display = ('title', 'path_video', 'created_by', 'created_at')
    prepopulated_fields = {"slug": ("title",)}
admin.site.register(Video, VideoAdmin)
# admin.site.register(Video)

admin.site.register(CategoryVideo)
admin.site.register(LessonCategory)


class LessonsFocusZoneVideoInline(admin.StackedInline):
    model = LessonsFocusZoneVideo
    
class LessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'user_id', 'lesson_category_id', 'created_at')
    search_fields = ['user_id__email', 'user_id__first_name', 'user_id__last_name', 'title',]
    inlines = [LessonsFocusZoneVideoInline]
admin.site.register(Lesson, LessonAdmin)

admin.site.register(ImageLibrary)
class ExerciseLibraryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("title",)}
    list_display = ('title', 'user', 'lesson_category', 'created_at')
admin.site.register(ExerciseLibrary, ExerciseLibraryAdmin)
class SevenStageSwingCategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
admin.site.register(SevenStageSwingCategory, SevenStageSwingCategoryAdmin)
class SevenStageSwingLibraryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("title",)}
admin.site.register(SevenStageSwingLibrary, SevenStageSwingLibraryAdmin)
admin.site.register(StudentsOfCoach)
admin.site.register(LessonsOfStudent)
admin.site.register(LessonGolfSwing)
# ====================================

admin.site.register(PaymentLogVideoCourse)

class CategoryCourseAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
admin.site.register(CategoryCourse, CategoryCourseAdmin)

admin.site.register(VideoCourse)
admin.site.register(VideoCoursePrice)
admin.site.register(VideoCourseTracking)

class PageViewAdmin(admin.ModelAdmin):
    list_display = ('user', 'path_name', 'created_at')
admin.site.register(PageView, PageViewAdmin)

class UserProfileInline(admin.StackedInline):
    model = Profile
    max_num = 1
    can_delete = False

class UserAdmin(AuthUserAdmin):
    inlines = [UserProfileInline]
   
    CMR_FUNCTION_NAME = {
       'UPDATE': 'update',
       'CREATE': 'create',
    }
   
    def profile_crm(self, data, fucntion_name, token = None):
        _profile = data.profile
        _send_data = {
            'profile': {
                'address': _profile.address,
                'city': _profile.city,
                # 'state': _profile.state,
                'handicap': _profile.handicap,
                'phone': _profile.phone,
                'country': _profile.country_id.name if _profile.country_id else "",
                'postcode': _profile.post_code,
            },
            'first_name': data.first_name,
            'last_name': data.last_name,
            'email': data.email,
            'gender':  _profile.gender,
        }
        if fucntion_name == self.CMR_FUNCTION_NAME['CREATE']:
            _crm_response = create_profile_via_zapply(_send_data)
        elif fucntion_name == self.CMR_FUNCTION_NAME['UPDATE']:
            _crm_response = update_profile_via_zapply(_send_data, token)
        
        # print('=====fucntion_name, _crm_response', fucntion_name, _crm_response)
        
        if 'result' in _crm_response and _crm_response['result'] and 'token' in _crm_response and _crm_response['token']:
            data.profile.token_lead = _crm_response['token']
            data.profile.save()
        # print('====data------', data)
        # print('======update_profile_crm', self, data, token)
        
       
   
    def save_model(self, request, obj, form, change):
        # print('======change', change)
        
        # _get = get_zappli_profile('uKnAUDFfktjv44sDCzcD7F')
        # print('------------', _get)
        if change is True:
            try:
                _profile = obj.profile
                # print('=====has profile', _profile)
                if _profile.token_lead is None:
                    self.profile_crm(obj, self.CMR_FUNCTION_NAME['CREATE'])
                else:
                    self.profile_crm(obj, self.CMR_FUNCTION_NAME['UPDATE'], obj.profile.token_lead)
            except User.profile.RelatedObjectDoesNotExist:
                # print('=====no profile')
                _profile = Profile.objects.create(user=obj)
                self.profile_crm(obj, self.CMR_FUNCTION_NAME['CREATE'])
            except Exception as e:
                pass
                # print('=====other error', e)
        super().save_model(request, obj, form, change)

# unregister old user admin
admin.site.unregister(User)
# register new user admin
admin.site.register(User, UserAdmin)

# 
admin.site.register(ChatThread)
admin.site.register(Message)
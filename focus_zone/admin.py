from import_export.admin import ImportExportModelAdmin
from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as AuthUserAdmin
from api.models import *

class FocusZoneSubCategoryAdmin(ImportExportModelAdmin):
    list_display = ('name',)
admin.site.register(FocusZoneSubCategory, FocusZoneSubCategoryAdmin)

class FocusZoneAdmin(ImportExportModelAdmin):
    list_display = ('name', 'stage')
admin.site.register(FocusZone, FocusZoneAdmin)

class VideoLibraryAdmin(ImportExportModelAdmin):
    list_display = ('name', 'sort')
admin.site.register(VideoLibrary, VideoLibraryAdmin)

class FocusZoneVideoLibraryInlinesAdmin(admin.TabularInline):
    model = FocusZoneVideoLibrary
    # min_num = 3
    # max_num = 2
    # can_delete = False
    # extra = 0

class FocusZoneVideoAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_active', 'video_library', 'sub_category', 'created_by', 'created_at', 'updated_at')
    search_fields = ['title', 'created_by__first_name', 'created_by__last_name', ]
    inlines = [FocusZoneVideoLibraryInlinesAdmin,]
admin.site.register(FocusZoneVideo, FocusZoneVideoAdmin)

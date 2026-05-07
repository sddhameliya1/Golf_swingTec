
from import_export.admin import ImportExportModelAdmin
from django.contrib import admin
from golf_swings.models import *
# from api.models import GolfSwingTokenLog
# Register your models here.

# golf swing token type
class GolfSwingTokenTypeAdmin(ImportExportModelAdmin):
    list_display = ('name', 'description', 'order', 'visible', 'is_free', 'add_only_first_time')
admin.site.register(GolfSwingTokenType, GolfSwingTokenTypeAdmin)

class GolfSwingPaymentItemTokenAdmin(admin.TabularInline):
    model = GolfSwingPaymentItemToken
    extra = 1
class GolfSwingPaymentItemAdmin(ImportExportModelAdmin):
    list_display = ('name', 'type', 'price', 'order', 'is_best_value')
    inlines = [GolfSwingPaymentItemTokenAdmin,]
admin.site.register(GolfSwingPaymentItem, GolfSwingPaymentItemAdmin)


class GolfSwingPaymentLogItemAdmin(admin.TabularInline):
    model = GolfSwingPaymentLogItem
    extra = 0
class GolfSwingPaymentLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'payment_type', 'started_at', 'ended_at', 'last_time_billing', 'trial_started_at', 'trial_ended_at')
    search_fields = ['user__email', 'user__first_name', 'user__last_name', 'payment_type__name',]
    inlines = [GolfSwingPaymentLogItemAdmin,]
admin.site.register(GolfSwingPaymentLog, GolfSwingPaymentLogAdmin)

# admin.site.register(GolfSwingTokenLog)
class GolfSwingVideoAdmin(admin.ModelAdmin):
    list_display = ('golf_swing', 'type', 'name', 'video', 'video_thumb', 'created_at', 'updated_at')
    search_fields = ['golf_swing__description', 'golf_swing__user__email', 'golf_swing__user__first_name', 'golf_swing__user__last_name', 'type', 'name', 'video', 'video_thumb',]
admin.site.register(GolfSwingVideo, GolfSwingVideoAdmin)

# golf swing token
class GolfSwingTokenAdmin(admin.ModelAdmin):
    list_display = ('user', 'token_type', 'payment', 'valid_till', 'used', 'given_by', 'created_at')
    search_fields = ['user__email', 'user__first_name', 'user__last_name', 'token_type__name', 'valid_till', ]
admin.site.register(GolfSwingToken, GolfSwingTokenAdmin)

# Golf swing 
class GolfSwingVideoAdminInline(admin.TabularInline):
    model = GolfSwingVideo
class GolfSwingAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'status', 'created_at', 'updated_at', )
    search_fields = ['user__email', 'user__first_name', 'user__last_name', 'date', 'status', ]
    inlines = (GolfSwingVideoAdminInline, )
admin.site.register(GolfSwing, GolfSwingAdmin)

class GolfSwingTokenLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'token_type', 'token', 'content_object', 'created_by', 'created_at', 'updated_at', )
    search_fields = ['user__email', 'user__first_name', 'user__last_name', 'token_type__name', ]
admin.site.register(GolfSwingTokenLog, GolfSwingTokenLogAdmin)

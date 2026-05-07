from django.utils.timezone import now
from django.db import models
from django.contrib.auth.models import User
import json
import uuid
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes import fields
from ckeditor_uploader.fields import RichTextUploadingField
from django.dispatch import receiver
from django.db.models import Q

# Create your models here.
from api.paypal_lib import cancel_subscription
from .helpers import save_video_thumb
from lib import stripe


def membership_plan_icon_upload_file(instance,filename):
    # import os
    from django.utils.timezone import now
    # filename_base, filename_ext = os.path.splitext(filename)
    filename = now().strftime("%Y%m%d%H%M%S")
    # filename = instance.uuid#+filename_ext.lower()
    return "image/membership_plan_icon/{filename}".format(filename=filename)

# ==========
# GOLF SWINGS FEATURE (TOKEN, PAYMENT LOG, GOLF SWINGS, VIDEO)
# ==========

# Table golf swing token type
class GolfSwingTokenType(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    order = models.IntegerField(default=0)
    visible = models.BooleanField(default=True)
    is_free = models.BooleanField(default=False)
    add_only_first_time = models.BooleanField(default=False, help_text="Add only first time after register")
    default_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ('order',)
    
    def __str__(self):
        return self.name

# Table payment_log type 
class GolfSwingPaymentItem(models.Model):
    MEMBERSHIP_TYPE = 1
    ON_DEMAND_TYPE = 2
    TYPE = (
       (MEMBERSHIP_TYPE, 'Membership'),
       (ON_DEMAND_TYPE, 'On Demand'),
    )

    name = models.CharField(max_length=255, null=True, blank=True, default='Token')
    type = models.IntegerField(choices=TYPE, default=MEMBERSHIP_TYPE)
    # token = models.IntegerField(default=0, help_text="Online Lesson Token")
    # facetime_lesson_token = models.IntegerField(default=0, help_text="Facetime Lesson token")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    description = RichTextUploadingField(null=True, blank=True)
    paypal_plan_id = models.CharField(max_length=255, null=True, blank=True)
    paypal_plan_for_first_time_id = models.CharField(max_length=255, null=True, blank=True, help_text="Have trial 7 day for first time after register")
    stripe_product_id = models.CharField(max_length=255, null=True, blank=True)
    stripe_price_id = models.CharField(max_length=255, null=True, blank=True)
    icon = models.ImageField(upload_to=membership_plan_icon_upload_file,null=True, blank=True)
    order = models.IntegerField(default=0)
    text_color = models.CharField(max_length=20, null=True, blank=True)
    is_best_value = models.BooleanField(default=False, help_text="Best value highlight")

    class Meta:
        ordering = ('order',)
    
    def __str__(self):
        return self.name

# Table payment_log type 
class GolfSwingPaymentItemToken(models.Model):
    payment_item = models.ForeignKey(GolfSwingPaymentItem, related_name="payment_item_token_item", on_delete=models.CASCADE)
    token_type = models.ForeignKey(GolfSwingTokenType, related_name="payment_item_token_type", on_delete=models.CASCADE)
    number_of_token = models.IntegerField(default=0)
    valid_in = models.IntegerField(default=0, help_text="Valid in x days")

    class Meta:
        ordering = ('-id',)
    
    def __str__(self):
        return '%s (%s)' % (self.payment_item.name, self.token_type.name)

# Table payment_log 
class GolfSwingPaymentLog(models.Model):
    user = models.ForeignKey(User, related_name="user_payment_log_golf_swing", on_delete=models.CASCADE, blank=True, null=True)
    payment_type = models.ForeignKey(GolfSwingPaymentItem, related_name="payment_log_golf_swing_type", on_delete=models.SET_NULL, blank=True, null=True)
    payment_type_total_token = models.IntegerField(null=True, blank=True)
    started_at = models.DateTimeField(blank=True, null=True)
    ended_at = models.DateTimeField(blank=True, null=True)
    last_time_billing = models.DateTimeField(null=True, blank=True)
    next_time_billing = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    trial_started_at = models.DateTimeField(blank=True, null=True)
    trial_ended_at = models.DateTimeField(blank=True, null=True)
    paypal_log = models.TextField(null=True)
    paypal_log_status = models.TextField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('created_at',)

    def __str__(self):
        return '%s (%s)' % (self.user, self.payment_type)
    
    def save(self, *args, **kwargs):
        if self.pk and self.ended_at:
            # cancel_subscription(self)
            paypal_log = json.loads(self.paypal_log)
            if "id" in paypal_log:
                try:
                    stripe.cancel_subscription(paypal_log['id'])
                except:
                    pass
        super(GolfSwingPaymentLog, self).save(*args, **kwargs)

    @classmethod
    def get_membership_logs(self, user):
        return self.objects.filter(
                Q(user=user) & 
                Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE)
        )
    @classmethod
    def get_active_membership_logs(self):
        return self.objects.filter(
                Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) &
                # Q(
                #     Q(trial_ended_at__isnull=True) |
                #     Q(trial_ended_at__lte=now())
                # ),
                Q(
                    Q(ended_at__isnull=True) | 
                    Q(ended_at__gte=now())
                )
            )
    @classmethod
    def get_expired_membership_logs(self):
        return self.objects.filter(
                Q(payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) &
                Q(ended_at__isnull=False),
                Q(ended_at__lte=now())
            )

# Table payment_log 
class GolfSwingPaymentLogItem(models.Model):
    payment_log = models.ForeignKey(GolfSwingPaymentLog, related_name="payment_log_golf_swing_item", on_delete=models.SET_NULL, blank=True, null=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    log_data = models.TextField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return '%s (#%s)' % (self.payment_log, self.pk)

# Table golf swing token 
class GolfSwingToken(models.Model):
    user = models.ForeignKey(User, related_name="user_golf_swing_token", on_delete=models.CASCADE, blank=True, null=True)
    payment = models.ForeignKey(GolfSwingPaymentLog, related_name="payment_log_golf_swing_token", on_delete=models.SET_NULL, blank=True, null=True)
    token_type = models.ForeignKey(GolfSwingTokenType, related_name="payment_log_golf_swing_token_type", on_delete=models.SET_NULL, blank=True, null=True)
    valid_till = models.DateTimeField(blank=True, null=True)
    used = models.BooleanField(default=False)
    given_by = models.ForeignKey(User, related_name="given_by_golf_swing_token", on_delete=models.CASCADE, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-valid_till',)
    
    def __str__(self):
        return self.user.email

    @classmethod
    def is_demo_account(self, user):
        return self.objects.filter(
                Q(user=user) & 
                Q(payment__ended_at__isnull=True) & 
                # Q(used=False) & 
                Q(token_type__add_only_first_time=True) & 
                Q(valid_till__gte=now())
            ).count() > 0

    @classmethod
    def is_demo_account_used_free_token(self, user):
        return self.objects.filter(
                Q(user=user) & 
                Q(payment__ended_at__isnull=True) & 
                Q(used=False) & 
                Q(token_type__add_only_first_time=True) & 
                Q(valid_till__gte=now())
            ).count() > 0

    @classmethod
    def available_token(self, user):
        is_demo_account = self.is_demo_account_used_free_token(user)
        _total_available_token = user.user_golf_swing_token.filter(
            Q(used=False) & 
            Q(valid_till__gte=now())
        )
        # if is_demo_account:
        #     _total_available_token = _total_available_token.filter(
        #         ~Q(payment__payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE) |
        #         (
        #             Q(token_type__add_only_first_time=True) &
        #             Q(payment__payment_type__type=GolfSwingPaymentItem.MEMBERSHIP_TYPE)
        #         )
        #     )
        #     return _total_available_token.distinct()
        # else:
        #     return _total_available_token.distinct()
        return _total_available_token.distinct()

# Table golf swing token log
class GolfSwingTokenLog(models.Model):
    CONTENT_TYPES__LESSON = 'lesson'
    
    
    user = models.ForeignKey(User, related_name="golf_swing_token_log_user", on_delete=models.CASCADE, blank=True, null=True)
    token_type = models.ForeignKey(GolfSwingTokenType, related_name="golf_swing_token_log_token_type", on_delete=models.SET_NULL, blank=True, null=True)
    token = models.ForeignKey(GolfSwingToken, related_name="golf_swing_token_log_token", on_delete=models.SET_NULL, blank=True, null=True)

    ## Can save Lesson or Golf Swing
    # https://docs.djangoproject.com/en/2.2/ref/contrib/contenttypes/#generic-relations
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, blank=True, null=True)
    object_id = models.PositiveIntegerField()
    content_object = fields.GenericForeignKey('content_type', 'object_id')

    created_by = models.ForeignKey(User, related_name="golf_swing_token_log_created_by", on_delete=models.SET_NULL, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('pk',)

    def __str__(self):
        return self.user.email
    

    @classmethod
    def filter_by_lessons(self):
        return self.objects.filter(
            Q(content_type__model=GolfSwingTokenLog.CONTENT_TYPES__LESSON),
        )

# Table golf swing 
class GolfSwing(models.Model):
    DRAFT_TYPE = 'draft'
    SUBMITTED_TYPE = 'submitted'
    EVALUATED_TYPE = 'evaluated'
    STATUS = (
       (DRAFT_TYPE, 'Draft'),
       (SUBMITTED_TYPE, 'Pending'),
       (EVALUATED_TYPE, 'Analysed'),
    )

    date = models.DateField(blank=True, null=True)
    user = models.ForeignKey(User, related_name="user_golf_swing", on_delete=models.CASCADE, blank=True, null=True)
    status = models.CharField(max_length=50, choices=STATUS, default=DRAFT_TYPE)
    description = RichTextUploadingField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    golf_swing_token_logs = fields.GenericRelation(GolfSwingTokenLog)

    class Meta:
        ordering = ('created_at',)

    def __str__(self):
        return self.user.email

# Table golf swing video
def golf_swings_upload_file(instance,filename):
    filename = instance.uuid
    return "golf_swings/video_library/{filename}".format(filename=filename)

def golf_swings_thumb_upload_file(instance,filename):
    filename = instance.uuid
    return "golf_swings/thumb_library/{filename}".format(filename=filename)

class GolfSwingVideo(models.Model):
    FACE_ON_TYPE = 'face_on'
    DOWN_THE_LINE_TYPE = 'down_the_line'
    STATUS = (
       (FACE_ON_TYPE, 'Face-on'),
       (DOWN_THE_LINE_TYPE, 'Down-the-line'),
    )

    type = models.CharField(max_length=50, choices=STATUS, default=FACE_ON_TYPE)

    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    video = models.FileField(upload_to = golf_swings_upload_file, null=True, blank=True)
    video_thumb = models.ImageField(upload_to = golf_swings_thumb_upload_file, null=True, blank=True)
    name = models.CharField(max_length=255, null=True, blank=True)
    golf_swing = models.ForeignKey(GolfSwing, related_name="golf_swing_video", on_delete=models.CASCADE, blank=True, null=True)
    
    class Meta:
        ordering = ('pk', 'type')

    def __str__(self):
        return self.golf_swing.user.email

@receiver(models.signals.post_save, sender=GolfSwingVideo)
def update_video_thumb(sender, instance, created, **kwargs):
    if not instance.video_thumb and instance.video and instance.video.url:
        save_video_thumb(instance)
# ==========
# END GOLF SWINGS FEATURE
# ==========
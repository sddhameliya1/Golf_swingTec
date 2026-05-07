from django.db import models
from django.contrib.auth.models import User
from taggit.managers import TaggableManager
from s3direct.fields import S3DirectField
from django.db import transaction
import uuid
from ckeditor.fields import RichTextField
from ckeditor_uploader.fields import RichTextUploadingField
from django.contrib.contenttypes import fields
from django.utils.text import slugify 
from django.utils.crypto import get_random_string
from django.core.validators import validate_image_file_extension

from .tasks import *
from django.db.models.signals import post_save
from django.dispatch import receiver
from .paypal_lib import cancel_subscription
from golf_swings.models import GolfSwing, GolfSwingTokenLog
from focus_zone.models import *
from .helpers import save_video_thumb

from api.common.models.base import SoftDeleteModel, DateTimeModel
# Create your models here.


# ===========
# FUNCTION
# ===========

def unique_slugify(instance, slug):
    model = instance.__class__
    unique_slug = slug
    while model.objects.filter(slug=unique_slug).exists():
        unique_slug = slug + get_random_string(length=4)
    return unique_slug

def membership_plan_icon_upload_file(instance,filename):
    # import os
    from django.utils.timezone import now
    # filename_base, filename_ext = os.path.splitext(filename)
    filename = now().strftime("%Y%m%d%H%M%S")
    # filename = instance.uuid#+filename_ext.lower()
    return "image/membership_plan_icon/{filename}".format(filename=filename)


# ===========
# TABLE
# ===========

# Table Country
class Country(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name

# Table Practice_membership
class PracticeMembership(models.Model):
    title = models.CharField(max_length=200,null=False)
    subtitle = models.CharField(max_length=200, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    price_off = models.DecimalField(max_digits=10, decimal_places=2, default=0, null=True)
    number_of_days = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ('title',)

    def __str__(self):
        return self.title

# Table lesson_membership
class LessonMembership(models.Model):
    title = models.CharField(max_length=200, null=False)
    subtitle = models.CharField(max_length=200, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    price_off = models.DecimalField(max_digits=10, decimal_places=2, default=0, null=True)
    number_of_days = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ('title',)

    def __str__(self):
        return self.title

# Table payment_log 
class PaymentLog(models.Model):
    user_id = models.ForeignKey(User, on_delete=models.CASCADE, blank=False, null=False)
    practice_membership_id = models.ForeignKey(PracticeMembership, on_delete=models.SET_NULL, blank=True, null=True)
    lesson_membership_id = models.ForeignKey(LessonMembership, on_delete=models.SET_NULL, blank=True, null=True)
    started_at = models.DateTimeField(blank=True, null=True)
    ended_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField()
    paid = models.BooleanField(default=False)
    paypal_log = models.TextField(null=True)
    paypal_log_status = models.TextField(null=True)

    class Meta:
        ordering = ('created_at',)

    def __str__(self):
        return self.user_id.email
    
    def save(self, *args, **kwargs):
        if self.pk and self.ended_at:
            cancel_subscription(self)
        super(PaymentLog, self).save(*args, **kwargs)

# Table Profile
class Profile(models.Model):
    ONLINE_CLIENT = '1'
    VENUE_CLIENT = '2'
    USER_TYPE = (
       (ONLINE_CLIENT, 'Online Client'),
       (VENUE_CLIENT, 'Venue Client'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    country_id = models.ForeignKey(Country, on_delete=models.SET_NULL, blank=True, null=True)
    state = models.CharField(max_length=100, null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    address = models.CharField(max_length=100, null=True, blank=True)
    post_code = models.IntegerField(blank=True, null=True)
    handicap = models.IntegerField(default=0, null=True, blank=True)
    birthday = models.DateField(blank=True, null=True)
    gender = models.BooleanField(blank=True, null=True)
    invited = models.BooleanField(default=False, blank=True, null=True)
    phone = models.CharField(max_length=50, null=True, blank=True)
    token = models.CharField(max_length=100, null=True, blank=True)
    token_lead = models.CharField(max_length=100, null=True, blank=True)
    forgot_password_token = models.TextField(null=True, blank=True)
    # paid = models.BooleanField(default=False)
    payment_log_practice = models.ForeignKey(PaymentLog, related_name="payment_log_practice", on_delete=models.SET_NULL, blank=True, null=True)
    payment_log_lesson = models.ForeignKey(PaymentLog, related_name="payment_log_lesson", on_delete=models.SET_NULL, blank=True, null=True)
    free_expiration_date = models.DateTimeField(blank=True, null=True)
    stripe_customer_id = models.CharField(max_length=100, null=True, blank=True)
    user_type = models.CharField(max_length=10, choices=USER_TYPE, default=ONLINE_CLIENT, blank=True)

    class Meta:
        ordering = ('user',)
    
    def __str__(self):
        return self.user.email

def image_category_video_upload_file(instance,filename):
    filename = instance.uuid
    return "image/image_category_video/{filename}".format(filename=filename)

# Table Category
class Category(models.Model):
    name = models.CharField(max_length=200, null=False)
    description = models.TextField(null=True)
    slug = models.CharField(max_length=200, null=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    path_icon = models.ImageField(upload_to=image_category_video_upload_file,null=True, blank=True)
    tags = TaggableManager()
    videos = models.ManyToManyField('Video', through='CategoryVideo')

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name

def video_upload_file(instance,filename):
    filename = instance.uuid
    return "video/video_library/{filename}".format(filename=filename)

def thumb_upload_file(instance,filename):
    filename = instance.uuid
    return "video/thumb_library/{filename}".format(filename=filename)

# Table video
class Video(models.Model):
    title = models.CharField(max_length=200, null=False)
    description = RichTextUploadingField(blank=True, null=True)
    # description = models.TextField(null=True)
    slug = models.CharField(max_length=200, null=True, unique=True)
    tags = TaggableManager(blank=True)
    is_display = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    path_video = models.FileField(upload_to = video_upload_file, null=True, blank=True)
    path_thumb = models.ImageField(upload_to = thumb_upload_file, null=True, blank=True)
    # path_thumb = S3DirectField(dest='image_destination', blank=True,  null=True)
    # path_video = S3DirectField(dest='video_destination', blank=True,  null=True)
    categories = models.ManyToManyField('Category', through='CategoryVideo')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)

    class Meta:
        ordering = ('-updated_at',)

    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        # slug save
        if not self.slug:
            self.slug = unique_slugify(self, slugify(self.title))
        # ========================

        print("Call save in video")
        # optional parameter to indicate whether perform
        # conversion or not. Defaults to True
        do_conversion = kwargs.pop('do_conversion', True)

        # print("--create----")
        # do something only when the entry is created
        # if not self.pk:
        #     super(Video, self).save(*args, **kwargs)

        print("--update---", do_conversion)
        # do something every time the entry is updated
        if do_conversion and self.pk and self.path_video:
            # convert_mp4(self.pk)
            convert_mp4.delay(self.pk)
            # transaction.on_commit(lambda: convert_mp4.delay(self.pk))

        print("--call parent---")
        # then call the parent save:
        super(Video, self).save(*args, **kwargs)

@receiver(models.signals.post_save, sender=Video)
def update_video_thumb(sender, instance, created, **kwargs):
    if not instance.path_thumb and instance.path_video and instance.path_video.url:
        save_video_thumb(instance)


# Table category_video
class CategoryVideo(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, blank=False, null=False)
    video = models.ForeignKey(Video, on_delete=models.CASCADE, blank=False, null=False) 

    def __str__(self):
        return self.category.name + ' - ' + self.video.title
        
# ==========================================================================================

class LessonCategory(models.Model):
    name = models.CharField(max_length=200, null=False)
    description = models.TextField(null=True)
    slug = models.CharField(max_length=200, null=True, unique=True)   

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name

class Lesson(models.Model):
    user_id = models.ForeignKey(User, on_delete=models.CASCADE, blank=False, null=False)
    lesson_category_id = models.ForeignKey(LessonCategory, on_delete=models.SET_NULL, blank=False, null=True)
    title = models.CharField(max_length=255, null=False)
    subtitle = models.CharField(max_length=255, blank=True, null=True)
    body = RichTextUploadingField(blank=True, null=True)
    slug = models.CharField(max_length=255, null=True, unique=True)
    tags = TaggableManager()
    is_display = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(blank=True, null=True)
    students_of_coaches = models.ManyToManyField('StudentsOfCoach', through='LessonsOfStudent')
    # golf_swing = models.ForeignKey(GolfSwing, related_name="lesson_golf_swing", on_delete=models.SET_NULL, blank=True, null=True)
    golf_swing_token_logs = fields.GenericRelation(GolfSwingTokenLog)
    focus_zone = models.ForeignKey(FocusZone, on_delete=models.SET_NULL, blank=False, null=True)
    
    class Meta:
        ordering = ('-pk',)

    def __str__(self):
        return self.title + ' - ' + self.user_id.email
    
    def focus_zone_video(self):
        return None

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, slugify(self.title))
        super().save(*args, **kwargs)

class LessonsFocusZoneVideo(models.Model):
    lesson = models.ForeignKey(Lesson, related_name='lesson_of_lessons_focus_zone_video', on_delete=models.CASCADE, blank=False, null=False) 
    focus_zone_video = models.ForeignKey(FocusZoneVideo, related_name='focus_zone_video_of_lessons_focus_zone_video', on_delete=models.CASCADE, blank=False, null=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return '%s #%s' % (self.lesson.title, self.focus_zone_video_library.id)

def image_library_upload_file(instance,filename):
    import os
    from django.utils.timezone import now
    filename_base, filename_ext = os.path.splitext(filename)
    # filename = now().strftime("%Y%m%d%H%M%S")
    filename = instance.uuid#+filename_ext.lower()
    return "image/image_library/{user}/{filename}".format(user=instance.user_id.id, filename=filename)

class ImageLibrary(models.Model):
    user_id = models.ForeignKey(User, on_delete=models.CASCADE, blank=False, null=False)
    title = models.CharField(max_length=255, null=False)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    # image = S3DirectField(dest='image_destination', blank=True,  null=True)
    image = models.ImageField(upload_to=image_library_upload_file,null=True, blank=True, validators=[validate_image_file_extension])
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        ordering = ('-id', '-created_at')

    def __str__(self):
        return self.user_id.email + ' - ' + self.title

class ExerciseLibrary(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    lesson_category = models.ForeignKey(LessonCategory, related_name = 'use_exercise_library', on_delete=models.SET_NULL, blank=False, null=True)
    title = models.CharField(max_length=255, null=False)
    subtitle = models.CharField(max_length=255, blank=True, null=True)
    slug = models.SlugField(null=True, blank=False, unique=True)
    body = RichTextUploadingField(blank=True, null=True)
    is_display = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ('title',)

    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, slugify(self.title))
        super().save(*args, **kwargs)

class SevenStageSwingCategory(models.Model):
    name = models.CharField(max_length=200, null=False)
    description = models.TextField(null=True)
    slug = models.SlugField(null=True, blank=False, unique=True)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ('order',)

    def __str__(self):
        return self.name                

class SevenStageSwingLibrary(models.Model):
    seven_stage_swing_category = models.ForeignKey(SevenStageSwingCategory, related_name = 'seven_stage_swing_category_and_library', on_delete=models.SET_NULL, blank=False, null=True)
    title = models.CharField(max_length=255, null=False)
    subtitle = models.CharField(max_length=255, blank=True, null=False)
    slug = models.SlugField(null=True, blank=False, unique=True)
    body = RichTextUploadingField(blank=True, null=True)
    is_display = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ('title',)

    def __str__(self):
        return self.title   

class StudentsOfCoach(models.Model):
    coach = models.ForeignKey(User, related_name='coach_students_of_coach', on_delete=models.CASCADE, blank=False, null=False)
    member = models.ForeignKey(User, related_name='member_students_of_coach', on_delete=models.CASCADE, blank=False, null=False) 
    lessons = models.ManyToManyField('Lesson', through='LessonsOfStudent')
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    def __str__(self):
        return self.coach.email + ' - ' + self.member.email  

class LessonsOfStudent(models.Model):
    students_of_coach = models.ForeignKey(StudentsOfCoach, related_name='students_of_coach_with_lessons_of_student', on_delete=models.CASCADE, blank=False, null=False)
    lesson = models.ForeignKey(Lesson, related_name='lesson_with_lessons_of_student', on_delete=models.CASCADE, blank=False, null=False) 
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    
    def __str__(self):
        return self.lesson.title + '(' + self.students_of_coach.member.email + ' - ' + self.students_of_coach.coach.email + ')'                 

# ========================================================================

# Courses category
def image_category_course(instance,filename):
    filename = instance.uuid
    return "image/image_category_course/{filename}".format(filename=filename)

class CategoryCourse(models.Model):
    name = models.CharField(max_length=200, null=True, blank=True)
    slug = models.CharField(max_length=200, null=True, blank=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    image = models.ImageField(upload_to=image_category_course,null=True, blank=True)
    description_short = models.TextField(blank=True, null=True)
    description = RichTextUploadingField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=1, null=True, blank=True)
    price_off = models.DecimalField(max_digits=10, decimal_places=2, default=0, null=True, blank=True)
    is_ready_sell = models.BooleanField(default=False)
    

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name


# Table Course Price
class VideoCoursePrice(models.Model):
    title = models.CharField(max_length=200, null=True, blank=True)
    subtitle = models.CharField(max_length=200, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=1, null=True, blank=True)
    price_off = models.DecimalField(max_digits=10, decimal_places=2, default=0, null=True, blank=True)

    class Meta:
        ordering = ('title',)

    def __str__(self):
        return self.title

# Table payment_log 
class PaymentLogVideoCourse(models.Model):
    user = models.ForeignKey(User, related_name="user_payment_log_video_course", on_delete=models.CASCADE, blank=True, null=True)
    video_course_price = models.ForeignKey(VideoCoursePrice, related_name="video_course_price_payment_log", on_delete=models.SET_NULL, blank=True, null=True)
    started_at = models.DateTimeField(blank=True, null=True)
    # ended_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField()
    paid = models.BooleanField(default=False)
    paypal_log = models.TextField(null=True)
    paypal_log_status = models.TextField(null=True)
    category_course = models.ForeignKey(CategoryCourse, related_name="category_course_w_payment_log_video_course", on_delete=models.SET_NULL, blank=True, null=True)

    class Meta:
        ordering = ('created_at',)

    def __str__(self):
        result = self.user.username + ' - ' + str(self.paid) + ' - ('
        if self.video_course_price is not None :
            result += self.video_course_price.title + ")"
        else:
            result += "null)"
        return result
    
    # def save(self, *args, **kwargs):
    #     if self.pk and self.ended_at:
    #         cancel_subscription(self)
    #     super(PaymentLogVideoCourse, self).save(*args, **kwargs)


# Table Category

def video_course_upload_file(instance,filename):
    filename = instance.uuid
    return "video_course/video_library/{filename}".format(filename=filename)

def thumb_course_upload_file(instance,filename):
    filename = instance.uuid
    return "video_course/thumb_library/{filename}".format(filename=filename)

# Table video
class VideoCourse(models.Model):
    title = models.CharField(max_length=200, null=False)
    description = RichTextUploadingField(blank=True, null=True, config_name='upload_video_course')
    slug = models.CharField(max_length=200, null=True, unique=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    
    path_video = models.FileField(upload_to = video_course_upload_file, null=True, blank=True)
    path_thumb = models.ImageField(upload_to = thumb_course_upload_file, null=True, blank=True)
    last_modified = models.CharField(default = '0', max_length=500, null=True, blank=True)
    size = models.CharField(default = '0', max_length=500, null=True, blank=True)
    
    category_course = models.ForeignKey(CategoryCourse, related_name="video_category_course", on_delete=models.CASCADE, blank=True, null=True)
    
    class Meta:
        ordering = ('pk',)

    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        # slug save
        if not self.slug:
            self.slug = unique_slugify(self, slugify(self.title))
        # ========================

        print("Call save in video course")
        # optional parameter to indicate whether perform
        # conversion or not. Defaults to True
        do_conversion = kwargs.pop('do_conversion', True)

        print("create----")
        # do something only when the entry is created
        # if not self.pk:
        #     super(Video, self).save(*args, **kwargs)

        print("update---")
        # do something every time the entry is updated
        if do_conversion and self.pk and self.path_video:
            print("=== Update Video in model ===")
            transaction.on_commit(lambda: convert_mp4_video_course.delay(self.pk))
            print("=== End update video in model ===")

        print("call parent---")
        # then call the parent save:
        super(VideoCourse, self).save(*args, **kwargs)

class VideoCourseTracking(models.Model):
    user = models.ForeignKey(User, related_name="user_w_video_course_tracking", on_delete=models.CASCADE, blank=True, null=True)
    category_course = models.ForeignKey(CategoryCourse, related_name="category_course_w_video_course_tracking", on_delete=models.SET_NULL, blank=True, null=True)
    video_course = models.ForeignKey(VideoCourse, related_name="video_course_w_video_course_tracking", on_delete=models.SET_NULL, blank=True, null=True)
    is_watched = models.BooleanField(default=False)
    percent_watched = models.SmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)

    class Meta:
        ordering = ('pk',)

    def __str__(self):
        return self.video_course.title

class LessonGolfSwing(models.Model):
    lesson = models.ForeignKey(Lesson, related_name='lesson_golf_swing_lesson', on_delete=models.CASCADE, blank=False, null=False) 
    golf_swing = models.ForeignKey(GolfSwing, related_name='lesson_golf_swing_golf_swing', on_delete=models.CASCADE, blank=False, null=False)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('pk',)
    
    def __str__(self):
        return '%s (%s)' % (self.lesson.title, self.golf_swing.user.email)                 

class PageView(models.Model):
    user = models.ForeignKey(User, related_name="user_pageview", on_delete=models.CASCADE, blank=True, null=True)
    path_name = models.CharField(max_length=200, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('pk',)
    
    def __str__(self):
        return self.user.email


# ===========
# OVERRIDE FUNCTION
# ===========

# custom __str__ user model
def default_user_name(self):
    return '%s %s (%s)' % (self.first_name, self.last_name, self.email)

# # Override save function to modify the Post data
# def user_save(self, *args, **kwargs):
#     if not self.pk:
#         # create user
#         print('=-=-=- create')
#         # user_profile = Profile.create(self.user)
#     else:
#         # Update user
#         print('=-=-=- update')
#         try:
#             print('has profile', self.profile)
#             _profile = self.profile
#         except:
#             _profile = Profile.objects.create(user=self)
#             print('no profile')
#         print('=-=-=-_profile', _profile)
#     super(User, self).save(*args, **kwargs)

User._meta.get_field('email')._unique = True
User.add_to_class("__str__", default_user_name)
# User.add_to_class("save", user_save)


# ---------------------------------------------------------------------------- #
#                                 Chat models                                  #
# ---------------------------------------------------------------------------- #

class ChatThread(DateTimeModel, SoftDeleteModel):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, related_name="user_chat_thread", on_delete=models.CASCADE, null=False)
    chat_name = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        ordering = ('pk',)

    def __str__(self):
        return self.user.email


class Message(DateTimeModel, SoftDeleteModel):
    TEXT_MESSAGE = 1
    IMAGE_MESSAGE = 2
    VIDEO_MESSAGE = 3
    MESSAGE_TYPE = (
       (TEXT_MESSAGE, 'Text Message'),
       (IMAGE_MESSAGE, 'Image attach'),
       (VIDEO_MESSAGE, 'Video attach'),
    )
    
    chat_thread = models.ForeignKey(ChatThread, related_name="message_chat_thread", on_delete=models.CASCADE, null=False)
    sender = models.ForeignKey(
        User,
        null=False,
        on_delete=models.CASCADE,
        related_name="sender_message"
    )
    receiver = models.ForeignKey(
        User,
        null=False,
        on_delete=models.CASCADE,
        related_name="receiver_message"
    )
    sender_role = models.IntegerField(null=True, blank=True)
    content = models.TextField(null=True)
    # image_lib = models.ForeignKey(ImageLibrary, on_delete=models.CASCADE, null=True, blank=True)
    # video_lib = models.ForeignKey(Video, on_delete=models.CASCADE, null=True, blank=True)
    image = models.URLField(null=True)  # message_type = Image attach
    video = models.URLField(null=True)  # message_type = Video attach
    image_thumb = models.URLField(null=True)  # message_type = Video attach
    image_height = models.IntegerField(null=True, blank=True)
    image_width = models.IntegerField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    is_notified = models.BooleanField(default=False)
    message_type = models.IntegerField(choices=MESSAGE_TYPE, default=TEXT_MESSAGE)

    class Meta:
        ordering = ('pk',)

    def __str__(self):
        content = {
            self.TEXT_MESSAGE: self.content,
            self.IMAGE_MESSAGE: self.image,
            self.VIDEO_MESSAGE: self.video,
        }
        text = "{0} --- {1} --- {2} --- Is notified: {3}, Is read: {4}".format(
            self.pk, 
            self.get_message_type_display(),
            content.get(self.message_type),
            self.is_notified,
            self.is_read,
        )
        return text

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
from django.dispatch import receiver
from .tasks import *
from api.constants import SEVEN_STAGE_SELECT, STAGE_0

def focus_zone_sub_category_picture_upload(instance, filename):
    return "image/focus_zone_sub_category/{filename}".format(filename=instance.uuid)

class FocusZoneSubCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    image = models.FileField(upload_to=focus_zone_sub_category_picture_upload, null=True, blank=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)

    class Meta:
        ordering = ('pk',)

    def __str__(self):
        return self.name

def focus_zone_picture_upload(instance, filename):
    return "image/focus_zone/{filename}".format(filename=instance.uuid)

class FocusZone(models.Model):
    name = models.CharField(max_length=100)
    stage = models.IntegerField(default=0, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    image = models.FileField(upload_to=focus_zone_picture_upload, null=True, blank=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)

    class Meta:
        ordering = ('pk',)

    def __str__(self):
        return self.name

def focus_zone_library_picture_upload(instance, filename):
    return "image/focus_zone_library/{filename}".format(filename=instance.uuid)

class VideoLibrary(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    sort = models.IntegerField(default=0, null=True, blank=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    image = models.FileField(upload_to=focus_zone_library_picture_upload, null=True, blank=True)

    class Meta:
        ordering = ('sort',)

    def __str__(self):
        return self.name

def video_upload_file(instance,filename):
    filename = instance.uuid
    return "video/focus_zone_video/{filename}".format(filename=filename)

def thumb_upload_file(instance,filename):
    filename = instance.uuid
    return "video/focus_zone_thumb/{filename}".format(filename=filename)

class FocusZoneVideo(models.Model):
    title = models.CharField(max_length=200, null=False)
    description = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    video = models.FileField(upload_to=video_upload_file, null=True, blank=True)
    thumb = models.FileField(upload_to=thumb_upload_file, null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    video_library = models.ForeignKey(VideoLibrary, related_name='focus_zone_library_with_focus_zone_video', on_delete=models.SET_NULL, blank=True, null=True)
    sub_category = models.ForeignKey(FocusZoneSubCategory, related_name='sub_category_library_with_focus_zone_video', on_delete=models.SET_NULL, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-updated_at',)

    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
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
        if do_conversion and self.pk and self.video:
            convert_mp4.delay(self.pk)

        super(FocusZoneVideo, self).save(*args, **kwargs)

@receiver(models.signals.post_save, sender=FocusZoneVideo)
def update_video_thumb(sender, instance, created, **kwargs):
    if not instance.video and instance.thumb and instance.video.url:
        save_video_thumb(instance)


class FocusZoneVideoLibrary(models.Model):
    focus_zone = models.ForeignKey(FocusZone, related_name='focus_zone_with_focus_zone_video_library', on_delete=models.CASCADE, blank=True, null=True) 
    # focus_zone_library = models.ForeignKey(FocusZoneVideoLibrary, related_name='focus_zone_library_with_focus_zone_video_library', on_delete=models.CASCADE, blank=True, null=True)
    focus_zone_video = models.ForeignKey(FocusZoneVideo, related_name='focus_zone_video_with_focus_zone_video_library', on_delete=models.CASCADE, blank=False, null=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return '%s - %s' % (self.focus_zone_video, self.focus_zone.name)
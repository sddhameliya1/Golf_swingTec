import os
import subprocess
import time
from django.utils.timezone import now, timedelta
import uuid

# import moviepy.editor as moviepy
from django.core.files.uploadedfile import SimpleUploadedFile
import tempfile
from celery.decorators import task
from celery import shared_task
# from django.core.files import File
import logging


convert_mp4_log = logging.getLogger('convert_mp4_log')
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

@task
def convert_mp4(video_id):
    from .models import FocusZoneVideo
    print("======= Start Convert mp4 =======", now())
    convert_mp4_log.debug("======= Start Convert mp4 =======", now())
    try:
        print('Convert_mp4 task', video_id)
        video = FocusZoneVideo.objects.get(pk=video_id)
        print('---Video----', video_id, video.title)
        convert_mp4_log.debug('---Video----', video_id, video.title)

        filename = video.video
        sourcefile = video.video.url
        # ffmpeg cannot deal with https?
        # sourcefile = sourcefile.replace("https","http")
        print("--Sourcefile: %s" % sourcefile)
        convert_mp4_log.debug("---Sourcefile: %s" % sourcefile)

        # temporary output image
        OUTPUT_VIDEO_EXT = 'mp4'
        OUTPUT_VIDEO_CONTENT_TYPE = 'video/mp4'
        random_str = uuid.uuid4().hex
        # OUTPUT_TMP_VIDEO_PATH = 'tmp/videos/70eea0731d3145c7ade4eb810c1e9cca.mp4'# % (random_str, OUTPUT_VIDEO_EXT)
        OUTPUT_TMP_VIDEO_PATH = 'tmp/focus_zone_videos/%s.%s' % (random_str, OUTPUT_VIDEO_EXT)
        # f_out = tempfile.NamedTemporaryFile(suffix="_%s.%s"%(random_str, OUTPUT_VIDEO_EXT), delete=False)
        # tmp_output_video = f_out.name
        tmp_output_video = os.path.join(BASE_DIR, OUTPUT_TMP_VIDEO_PATH)
        print('---tmp_output_video----', tmp_output_video)
        convert_mp4_log.debug('---tmp_output_video----', tmp_output_video)
        
        ffmpeg = "ffmpeg -y -i '%s' '%s'" % (sourcefile, tmp_output_video)
        # ffmpeg = "ffmpeg -y -i '%s' -ac 2 -b:v 2000k -c:a aac -c:v libx264 -b:a 160k -bf 0 -strict experimental -f mp4 '%s' -hide_banner" % (sourcefile, tmp_output_video)
        
        _video_title = video.title.lower()
        if '.mov' in _video_title: # .MOV VIDEO FORMAT
            # === convert .mov video to .mp4 with ffmpeg 
            # https://superuser.com/a/1555285
            # === convert .mov video to .mp4 with ffmpeg 
            # ffmpeg = "ffmpeg -i '%s' -c:v libx264 -c:a aac -vf format=yuv420p -movflags +faststart '%s'" % (sourcefile, tmp_output_video)
            ffmpeg = "ffmpeg -i '%s' -vcodec h264 -acodec aac '%s'" % (sourcefile, tmp_output_video)
            # ffmpeg = "ffmpeg -y -i '%s' '%s'" % (sourcefile, tmp_output_video)
            
        if '.avi' in _video_title: # .MOV VIDEO FORMAT
            # === convert .avi video to .mp4 with ffmpeg 
            # https://stackoverflow.com/questions/22748617/python-avi-to-mp4
            # ===
            # ffmpeg = "ffmpeg -i '%s' -c:v libx264 -c:a aac -vf format=yuv420p -movflags +faststart '%s'" % (sourcefile, tmp_output_video)
            ffmpeg = "ffmpeg -i '%s' -ac 2 -b:v 2000k -c:a aac -c:v libx264 -b:a 160k -bf 0 -strict experimental -f mp4 '%s'" % (sourcefile, tmp_output_video)
            
        print("-- Convert_mp4: %s" % ffmpeg)
        convert_mp4_log.debug("--- Convert_mp4: %s" % ffmpeg)
        try:
            ffmpegresult = subprocess.call(ffmpeg, shell=True)
            #also tried separately with following line:
            #ffmpegresult = commands.getoutput(ffmpeg)
            print("---------------FFMPEG---------------")
            print("----FFMPEGRESULT: %s" % ffmpegresult)
            convert_mp4_log.debug("----FFMPEGRESULT: %s" % ffmpegresult)
        except Exception as e:
            ffmpegresult = None
            #print("Failed to convert video file %s to %s" % (sourcefile, targetfile))
            # print("Failed to convert video file %s to %s" % (sourcefile, tmp_output_video))
            #print(traceback.format_exc())
            print("--- Error: %s" % e)
            convert_mp4_log.debug("---- Error: %s" % e)

        #vidfilename = "%s_%s.flv" % (teacher, video.id)
        vidfilename = "%s.%s" % (video.uuid, OUTPUT_VIDEO_EXT)
        #targetfile = "%svideos/flv/%s" % (settings.MEDIA_URL, vidfilename)

        # prepare an object with the generated temporary image
        # suf = SimpleUploadedFile(vidfilename, f_out.read(), content_type=OUTPUT_VIDEO_CONTENT_TYPE)
        with open(tmp_output_video, 'rb') as f:
            video_content = f.read()
            suf = SimpleUploadedFile(vidfilename, video_content, content_type=OUTPUT_VIDEO_CONTENT_TYPE)

            # upload converted video to S3 and set the name.
            # save set to False to avoid infinite loop
            video.video.save(video.uuid, suf, save=False)

            #video.flvfilename = vidfilename
            # add do_conversion=False to avoid infinite loop.
            # update_fields is needed in order to not delete video_thumbnail
            # if it did not exist when starting the task
            video.save(do_conversion=False, update_fields=['video'])

        # delete temporary output file
        os.remove(tmp_output_video)

        print('----------Save success--------')
        convert_mp4_log.debug('----------Save success--------')

    except FocusZoneVideo.DoesNotExist:
        print('Video Does Not Exist')
        convert_mp4_log.debug('Video Does Not Exist')
        
# =====
# Save video thumb after upload video
# =====
OUTPUT_IMAGE_EXT = 'jpg'
OUTPUT_IMAGE_CONTENT_TYPE = 'image/jpeg'
def save_video_thumb(video_id):
    from .models import FocusZoneVideo
    try:
        video = FocusZoneVideo.objects.get(pk=video_id)
        print('---save_video_thumb--', video.id)
        if not video.thumb and video.video and video.video.url:
            video_input_path = video.video.url
            # ffmpeg cannot deal with https?
            # video_input_path = video_input_path.replace("https","http")
            random_str = uuid.uuid4().hex
            OUTPUT_TMP_VIDEO_THUMB_PATH = 'tmp/focus_zone_videos_thumb/%s.%s' % (random_str, OUTPUT_IMAGE_EXT)
            tmp_output_video_thumb = os.path.join(BASE_DIR, OUTPUT_TMP_VIDEO_THUMB_PATH)
            ffmpeg = "ffmpeg -y -i '%s' -ss 00:00:01.000 -vframes 1 '%s'" % (video_input_path, tmp_output_video_thumb)
            try:
                ffmpegresult = subprocess.call(ffmpeg, shell=True)
                # ffmpegresult = subprocess.call(['ffmpeg', '-i', video_input_path, '-ss', '00:00:00.000', '-vframes', '1', img_output_path])
                print("---------------FFMPEG---------------")
                convert_mp4_log.debug('----------Save success--------')
                print("FFMPEGRESULT: %s" % ffmpegresult)
            except Exception as e:
                ffmpegresult = None
                #print("Failed to convert video file %s to %s" % (sourcefile, targetfile))
                # print("Failed to convert video file %s to %s" % (sourcefile, tmp_output_video))
                #print(traceback.format_exc())
                print("Error: %s" % e)

            vidfilename = "%s.%s" % (video.uuid, OUTPUT_IMAGE_EXT)
            with open(tmp_output_video_thumb, 'rb') as f:
                video_thumb_content = f.read()
                suf = SimpleUploadedFile(vidfilename, video_thumb_content, content_type=OUTPUT_IMAGE_CONTENT_TYPE)

                # upload converted video to S3 and set the name.
                # save set to False to avoid infinite loop
                video.thumb.save(video.uuid, suf, save=False)

                #video.flvfilename = vidfilename
                # add do_conversion=False to avoid infinite loop.
                # update_fields is needed in order to not delete video_thumbnail
                # if it did not exist when starting the task
                video.save(do_conversion=False, update_fields=['thumb'])
            
            os.remove(tmp_output_video_thumb)
            print('----------Save success--------')
            convert_mp4_log.debug('----------Save success--------')
    except FocusZoneVideo.DoesNotExist:
        print('ERRORS')
        convert_mp4_log.debug('ERRORS')
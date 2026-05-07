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
    from .models import Video
    print("======= Start Convert mp4 =======", now())
    convert_mp4_log.debug("======= Start Convert mp4 =======", now())
    try:
        print('Convert_mp4 task', video_id)
        video = Video.objects.get(pk=video_id)
        print('---Video----', video_id, video.title)
        convert_mp4_log.debug('---Video----', video_id, video.title)

        filename = video.path_video
        sourcefile = video.path_video.url
        # ffmpeg cannot deal with https?
        # sourcefile = sourcefile.replace("https","http")
        print("--Sourcefile: %s" % sourcefile)
        convert_mp4_log.debug("---Sourcefile: %s" % sourcefile)

        # temporary output image
        OUTPUT_VIDEO_EXT = 'mp4'
        OUTPUT_VIDEO_CONTENT_TYPE = 'video/mp4'
        random_str = uuid.uuid4().hex
        # OUTPUT_TMP_VIDEO_PATH = 'tmp/videos/70eea0731d3145c7ade4eb810c1e9cca.mp4'# % (random_str, OUTPUT_VIDEO_EXT)
        OUTPUT_TMP_VIDEO_PATH = 'tmp/videos/%s.%s' % (random_str, OUTPUT_VIDEO_EXT)
        # f_out = tempfile.NamedTemporaryFile(suffix="_%s.%s"%(random_str, OUTPUT_VIDEO_EXT), delete=False)
        # tmp_output_video = f_out.name
        tmp_output_video = os.path.join(BASE_DIR, OUTPUT_TMP_VIDEO_PATH)
        print('---tmp_output_video----', tmp_output_video)
        convert_mp4_log.debug('---tmp_output_video----', tmp_output_video)
        
        ffmpeg = "ffmpeg -y -i '%s' '%s'" % (sourcefile, tmp_output_video)
        # ffmpeg = "ffmpeg -y -i '%s' -ac 2 -b:v 2000k -c:a aac -c:v libx264 -b:a 160k -bf 0 -strict experimental -f mp4 '%s' -hide_banner" % (sourcefile, tmp_output_video)
        
        _video_title = video.title.lower()
        
        if '.mp4' in _video_title:
            print("---skip convert---")
            convert_mp4_log.debug("----skip convert---")
            return
        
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
            video.path_video.save(video.uuid, suf, save=False)

            #video.flvfilename = vidfilename
            # add do_conversion=False to avoid infinite loop.
            # update_fields is needed in order to not delete video_thumbnail
            # if it did not exist when starting the task
            video.save(do_conversion=False, update_fields=['path_video'])

        # delete temporary output file
        os.remove(tmp_output_video)

        print('----------Save success--------')
        convert_mp4_log.debug('----------Save success--------')

    except Video.DoesNotExist:
        print('Video Does Not Exist')
        convert_mp4_log.debug('Video Does Not Exist')

@task
def convert_mp4_video_course(video_id):
    print("======= Convert mp4 video course =======")
    from .models import VideoCourse
    try:
        print('Convert_mp4 task', video_id)
        video = VideoCourse.objects.get(pk=video_id)
        print('---Video----', video)

        filename = video.path_video
        sourcefile = video.path_video.url
        # ffmpeg cannot deal with https?
        sourcefile = sourcefile.replace("https","http")
        print("sourcefile: %s" % sourcefile)

        # temporary output image
        OUTPUT_VIDEO_EXT = 'mp4'
        OUTPUT_VIDEO_CONTENT_TYPE = 'video/mp4'
        f_out = tempfile.NamedTemporaryFile(suffix=".%s"%OUTPUT_VIDEO_EXT, delete=False)
        tmp_output_video = f_out.name

        #ffmpeg = "ffmpeg -i '%s' -qscale 0 -ar 44100 '%s'" % (sourcefile, vidfilename)
        # ffmpeg = "ffmpeg -y -i '%s' -qscale 0 -ar 44100 '%s'" % (sourcefile, tmp_output_video)
        ffmpeg = "ffmpeg -y -i '%s' '%s'" % (sourcefile, tmp_output_video)
        print("convert_mp4: %s" % ffmpeg)
        try:
            ffmpegresult = subprocess.call(ffmpeg, shell=True)
            #also tried separately with following line:
            #ffmpegresult = commands.getoutput(ffmpeg)
            print("---------------FFMPEG---------------")
            print("FFMPEGRESULT: %s" % ffmpegresult)
        except Exception as e:
            ffmpegresult = None
            #print("Failed to convert video file %s to %s" % (sourcefile, targetfile))
            # print("Failed to convert video file %s to %s" % (sourcefile, tmp_output_video))
            #print(traceback.format_exc())
            print("Error: %s" % e)

        #vidfilename = "%s_%s.flv" % (teacher, video.id)
        vidfilename = "%s.%s" % (video.uuid, OUTPUT_VIDEO_EXT)
        #targetfile = "%svideos/flv/%s" % (settings.MEDIA_URL, vidfilename)

        # prepare an object with the generated temporary image
        # suf = SimpleUploadedFile(vidfilename, f_out.read(), content_type=OUTPUT_VIDEO_CONTENT_TYPE)
        suf = SimpleUploadedFile(vidfilename, f_out.read(), content_type=OUTPUT_VIDEO_CONTENT_TYPE)

        # upload converted video to S3 and set the name.
        # save set to False to avoid infinite loop
        video.path_video.save(video.uuid, suf, save=False)

        # delete temporary output file
        os.remove(tmp_output_video)

        #video.flvfilename = vidfilename

        # add do_conversion=False to avoid infinite loop.
        # update_fields is needed in order to not delete video_thumbnail
        # if it did not exist when starting the task
        video.save(do_conversion=False, update_fields=['path_video'])
        print('----------Save success--------')

    except Exception as e:
        print('Exception convert video course: ', e)


# def convert_video_to_mp4_by_moviepy(video_id):
#     from .models import Video

#     try:
#         print('Convert_mp4 task', video_id)
#         video = Video.objects.get(pk=video_id)
#         print('---Video----', video)

#         # temporary output image
#         OUTPUT_VIDEO_EXT = 'mp4'
#         OUTPUT_VIDEO_CONTENT_TYPE = 'video/mp4'

#         vidfilename = "%s.%s" % (video.uuid, OUTPUT_VIDEO_EXT)

#         print('---Start convert---', video.title)
#         clip = moviepy.VideoFileClip(video.path_video.url)
#         clip.write_videofile(vidfilename, remove_temp=True, codec="libx264", audio_codec="aac")
#         print('---End convert---')

#         # prepare an object with the generated temporary image
#         # BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#         # video_path = os.path.join(BASE_DIR, vidfilename)
#         # video_file = open(video_path, 'rb')
#         # with open(video_path, 'rb') as f:
#             # video.path_video.save(video.uuid, File(f), save=False)
#         # print('---Upload video to S3---')
#         # suf = SimpleUploadedFile(vidfilename, video_file.read(), content_type=OUTPUT_VIDEO_CONTENT_TYPE)
#         # video.path_video.save(video.uuid, File(video_file), save=False)
#         # video_file.close()

#         # upload converted video to S3 and set the name.
#         # save set to False to avoid infinite loop
#         # video.path_video.save(video.uuid, suf, save=False)

#         # add do_conversion=False to avoid infinite loop.
#         # update_fields is needed in order to not delete video_thumbnail
#         # if it did not exist when starting the task
#         BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#         video_path = os.path.join(BASE_DIR, vidfilename)
#         # video_file = open(video_path, 'rb')
#         with open(video_path, 'rb') as f:
#             video.path_video.save(video.uuid, File(f), save=False)
#             video.save(do_conversion=False, update_fields=['path_video'])


#         # delete temporary output file
#         print('---Remove convert video---')
#         os.remove(video_path)


#         print('----------Save success--------')

#     except Video.DoesNotExist:
#         print('Video Does Not Exist')

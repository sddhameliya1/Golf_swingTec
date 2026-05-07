import subprocess
import tempfile
import os

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile

TABLE_TOTAL_ROW_CLASS = 'table-success'
TABLE_TOTAL_ROW_TYPE = 'TOTAL'

def is_coach(request):
  return request.user and request.user.groups.filter(name=settings.GROUP_NAME['COACH']).exists()

def is_member(request):
  return request.user and request.user.groups.filter(name=settings.GROUP_NAME['MEMBER']).exists()

# =====
# Save video thumb after upload video
# =====
OUTPUT_IMAGE_EXT = 'jpg'
OUTPUT_IMAGE_CONTENT_TYPE = 'image/jpeg'
def save_video_thumb(video):
  print('---save_video_thumb--', video.id)
  if not video.path_thumb and video.path_video and video.path_video.url:
    video_input_path = video.path_video.url
    # ffmpeg cannot deal with https?
    # video_input_path = video_input_path.replace("https","http")
    f_out = tempfile.NamedTemporaryFile(suffix=".%s"%OUTPUT_IMAGE_EXT, delete=False)
    img_output_path = f_out.name
    ffmpeg = "ffmpeg -y -i '%s' -ss 00:00:01.000 -vframes 1 '%s'" % (video_input_path, img_output_path)
    try:
      ffmpegresult = subprocess.call(ffmpeg, shell=True)
      # ffmpegresult = subprocess.call(['ffmpeg', '-i', video_input_path, '-ss', '00:00:00.000', '-vframes', '1', img_output_path])
      print("---------------FFMPEG---------------")
      print("FFMPEGRESULT: %s" % ffmpegresult)
    except Exception as e:
      ffmpegresult = None
      #print("Failed to convert video file %s to %s" % (sourcefile, targetfile))
      # print("Failed to convert video file %s to %s" % (sourcefile, tmp_output_video))
      #print(traceback.format_exc())
      print("Error: %s" % e)

    vidfilename = "%s.%s" % (video.uuid, OUTPUT_IMAGE_EXT)
    suf = SimpleUploadedFile(vidfilename, f_out.read(), content_type=OUTPUT_IMAGE_CONTENT_TYPE)
    video.path_thumb.save(video.uuid, suf, save=False)
    os.remove(img_output_path)
    video.save(do_conversion=False, update_fields=['path_thumb'])
    
def search_filtered_query(q_search):
  q = q_search.strip().split(" ")
  filtered_query = []
  for r in q:
    r = r.strip()
    if r: filtered_query.append(r)
  return filtered_query;
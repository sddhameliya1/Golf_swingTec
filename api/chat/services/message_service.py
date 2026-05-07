from api.models import Message, ImageLibrary, Video
from django.conf import settings

class MessageService:
    def get_current_user_role_id(self, user):
        member = user.groups.filter(name=settings.GROUP_NAME['MEMBER'])
        if member.exists():
            return member.first().id
        else:
            coach = user.groups.filter(name=settings.GROUP_NAME['COACH'])
            if coach.exists():
                return coach.first().id
        return 2        

    def create_message(self, data, chat_thread_id, current_user) -> Message:
        # sender_role = current_user.groups.first()
        sender_role = self.get_current_user_role_id(current_user)
        print("User: {0}, groups: {1}".format(current_user.email, sender_role))
        message_type = data.get("message_type")
        addon_data = {}
        if message_type == Message.IMAGE_MESSAGE:
            image_lib = ImageLibrary.objects.get(pk=data.get("media_library_id"))
            addon_data["image"] = image_lib.image.url
            addon_data["image_height"] = image_lib.image.height
            addon_data["image_width"] = image_lib.image.width

        elif message_type == Message.VIDEO_MESSAGE:
            video_lib = Video.objects.get(pk=data.get("media_library_id"))
            addon_data["video"] = video_lib.path_video.url
            addon_data["image_thumb"] = video_lib.path_thumb.url
            addon_data["image_height"] = video_lib.path_thumb.height
            addon_data["image_width"] = video_lib.path_thumb.width

        instance = Message.objects.create(
            chat_thread_id=chat_thread_id,
            content=data.get("content"),
            sender_id=current_user.id,
            receiver_id=current_user.id,
            sender_role=sender_role,
            message_type=message_type,
            **addon_data
        )
        return instance

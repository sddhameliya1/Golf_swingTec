from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from django.conf import settings
from rest_framework import viewsets
from rest_framework.decorators import api_view

from api.models import ChatThread, StudentsOfCoach
from .serializers import ChatThreadDetailSerializer
from .services.chat_thread_service import ChatThreadService
from .services.message_service import MessageService
from api.permissions import IsCoachMember, IsMember
from api.common.utils import is_date
from .cron import send_mail_unread_message_job
from api.helpers import is_coach
class ChatThreadViewSet(viewsets.ModelViewSet):
    serializer_class = ChatThreadDetailSerializer
    permission_classes = [IsAuthenticated, IsCoachMember]
    lookup_field = 'uuid'
    queryset = ChatThread.objects.order_by('-created_at')

    def retrieve(self, request, **kwargs):
        try:
            obj = ChatThread.objects.get(uuid=kwargs['uuid'])
            # Mark all messages read
            chat_thread_service = ChatThreadService()
            chat_thread_service.mark_all_read(
                chat_thread=obj, current_user=request.user)

            current_user = request.user
            groups = current_user.groups.all().values_list('name', flat=True)
            if list(groups) == [settings.GROUP_NAME['MEMBER']] and current_user.id != obj.user_id:
                raise ChatThread.DoesNotExist
            serializer = ChatThreadDetailSerializer(obj)

            resp_data = serializer.data
            resp_data['conversation'] = chat_thread_service.get_conversation(
                chat_thread_id=obj.id, current_user=request.user)
            
            resp_data['student_of_coach_id'] = None
            # student_of_coach_id
            if is_coach(request):
                query = StudentsOfCoach.objects.get(coach=request.user, member=obj.user)
                resp_data['student_of_coach_id'] = query.id
            return Response(resp_data)
        except ChatThread.DoesNotExist:
            return Response({'detail': 'ChatThread Not Found'}, status=status.HTTP_404_NOT_FOUND)

    @action(
        methods=["POST"],
        detail=True,
        url_path="/create",
        url_name="create message"
    )
    def create_message(self, request, *args, **kwargs):
        instance = self.get_object()
        lasted_update_time = request.data.get('lasted_update_time')
        obj = MessageService().create_message(data=request.data,
                                        chat_thread_id=instance.id, current_user=request.user)
        newest_message = []
        if lasted_update_time and is_date(lasted_update_time):
            newest_message = ChatThreadService().get_newest_conversation(chat_thread=instance,
                                                                         current_user=request.user, lasted_update_time=lasted_update_time)
        else:
            # lasted_update_time = null => get all
            newest_message = ChatThreadService().get_newest_conversation(chat_thread=instance,current_user=request.user)

        instance.save()
        return Response({'id': obj.id, 'newest_message': newest_message}, status=status.HTTP_200_OK)

    @action(
        methods=["GET"],
        detail=True,
        url_path="/newest-update",
        url_name="newest-update"
    )
    def newest_update(self, request, *args, **kwargs):
        instance = self.get_object()
        lasted_update_time = request.GET.get('lasted_update_time', None)
        newest_message = []
        updated_at = None
        if lasted_update_time and is_date(lasted_update_time):
            newest_message = ChatThreadService().get_newest_conversation(chat_thread=instance,
                                                                         current_user=request.user, lasted_update_time=lasted_update_time)
        else:
            # lasted_update_time = null => get all
            newest_message = ChatThreadService().get_newest_conversation(chat_thread=instance,current_user=request.user)
        updated_at = instance.updated_at

        return Response({
                'newest_message': newest_message,
                'updated_at': updated_at
            }, status=status.HTTP_200_OK)

    @action(
        methods=["GET"],
        detail=False,
        url_path="/my-students",
        url_name="my-students"
    )
    def my_students(self, request, *args, **kwargs):
        my_students = ChatThreadService().get_my_students(request.user)
        return Response({'my_students': my_students}, status=status.HTTP_200_OK)

    @action(
        methods=["GET"],
        detail=False,
        permission_classes=[IsMember],
        url_path="count/message-unread",
        url_name="count/message-unread"
    )
    def count_message_unread(self, request, *args, **kwargs):
        chat_thread_service = ChatThreadService()
        chat_thread = chat_thread_service.get_chat_thread_by_user(request.user)
        count = chat_thread_service.count_unread_message(chat_thread, request.user)
        return Response({'unread_message': count}, status=status.HTTP_200_OK)


@api_view(['POST'])
def execute_cronjob(request):
    
    if request.method == 'POST':
        action = request.POST.get("action")
        func_handler = {
            "SendMailUnreadMessageJob": lambda: send_mail_unread_message_job(),
        }
        handle = func_handler.get(action, None)
        if handle:
            handle()
            return Response({'detail': 'OK'}, status=status.HTTP_200_OK)           
 
    return Response({'detail': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)  
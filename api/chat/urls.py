from django.conf.urls import url, include
from django.urls import path

from .views import (
    ChatThreadViewSet,
    execute_cronjob
)

# list - create
chat_thread = ChatThreadViewSet.as_view({"get": "retrieve"})
message_create = ChatThreadViewSet.as_view({"post": "create_message"})
newest_update = ChatThreadViewSet.as_view({"get": "newest_update"})
my_students = ChatThreadViewSet.as_view({"get": "my_students"})
count_message_unread = ChatThreadViewSet.as_view({"get": "count_message_unread"})


urlpatterns = [
    path("<str:uuid>/detail", chat_thread),
    path("<str:uuid>/message/create", message_create),
    path("<str:uuid>/newest-update", newest_update),
    path("my-students", my_students),
    path("execute-cronjob", execute_cronjob),
    path("count/message-unread", count_message_unread),
]

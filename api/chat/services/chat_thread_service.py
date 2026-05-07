from api.models import ChatThread, StudentsOfCoach
from django.db import connection
from django.contrib.auth.models import Group
from django.conf import settings
from api.chat.serializers import ChatThreadDetailSerializer


class ChatThreadService:
    def get_chat_thread_by_user(self, user):
        threads = ChatThread.objects.filter(user_id=user.id)
        if threads.count() > 0:
            obj = threads.first()
        else:
            obj = ChatThread(user_id=user.id)
            obj.save()
        return obj

    def get_sender_role(self):
        queryset = Group.objects.all()
        return dict(
            admin_group=queryset.get(name=settings.GROUP_NAME["ADMIN"]).id,
            coach_group=queryset.get(name=settings.GROUP_NAME["COACH"]).id,
            member_group=queryset.get(name=settings.GROUP_NAME["MEMBER"]).id,
        )

    def get_current_user_role(self, user):
        user_groups = user.groups.values_list("name", flat=True)
        print("User: {0}, groups: {1}".format(user.email, user_groups))
        if settings.GROUP_NAME["MEMBER"] in user_groups:
            return settings.GROUP_NAME["MEMBER"]
        if settings.GROUP_NAME["COACH"] in user_groups:
            return settings.GROUP_NAME["COACH"]
        return settings.GROUP_NAME["ADMIN"]

    def get_conversation(self, chat_thread_id, current_user):
        all_roles = self.get_sender_role()
        coach_role = all_roles.get(settings.GROUP_NAME["COACH"])
        member_role = all_roles.get(settings.GROUP_NAME["MEMBER"])

        with connection.cursor() as cursor:
            query, param = (
                "SELECT \
                                CASE \
                                    WHEN api_message.message_type = 2 THEN ARRAY[api_message.image, api_message.image_width::varchar, api_message.image_height::varchar] \
                                    WHEN api_message.message_type = 3 THEN ARRAY[api_message.image_thumb, api_message.image_width::varchar, api_message.image_height::varchar, api_message.video] \
                                    ELSE ARRAY[api_message.content] \
                                END AS content_message, \
                                sender_id,\
                                CONCAT(auth_user.first_name, ' ', auth_user.last_name) AS sender_full_name,\
                                api_message.created_at AS created_at, \
                                CASE \
                                    WHEN api_message.sender_id = %s THEN 1 \
                                    ELSE 0 \
                                END AS is_author, \
                                CASE \
                                    WHEN api_message.sender_role = %s THEN 'member_group' \
                                    WHEN api_message.sender_role = %s THEN 'coach_group' \
                                    ELSE 'admin_group' \
                                END AS sender_role, \
                                api_message.id, \
                                CASE \
                                    WHEN api_message.is_read = true THEN 4 \
                                    ELSE 2 \
                                END AS status, \
                                api_message.message_type \
                            FROM api_message \
                            INNER JOIN auth_user ON api_message.sender_id = auth_user.id \
                            WHERE api_message.chat_thread_id = %s \
                            ORDER BY api_message.created_at",
                [current_user.id, member_role, coach_role, chat_thread_id],
            )

            cursor.execute(query, param)
            row = cursor.fetchall()

        return row

    def get_newest_conversation(
        self, chat_thread, current_user, lasted_update_time=None
    ):
        all_roles = self.get_sender_role()
        coach_role = all_roles.get(settings.GROUP_NAME["COACH"])
        member_role = all_roles.get(settings.GROUP_NAME["MEMBER"])

        # Mark all message as read
        self.mark_all_read(chat_thread, current_user)

        time_condition = (
            (" AND api_message.created_at > '%s'" % (lasted_update_time))
            if lasted_update_time
            else ""
        )

        with connection.cursor() as cursor:
            query = (
                "SELECT \
                                CASE \
                                    WHEN api_message.message_type = 2 THEN ARRAY[api_message.image, api_message.image_width::varchar, api_message.image_height::varchar] \
                                    WHEN api_message.message_type = 3 THEN ARRAY[api_message.image_thumb, api_message.image_width::varchar, api_message.image_height::varchar, api_message.video] \
                                    ELSE ARRAY[api_message.content] \
                                END AS content_message, \
                                sender_id,\
                                CONCAT(auth_user.first_name, ' ', auth_user.last_name) AS sender_full_name,\
                                api_message.created_at AS created_at,\
                                CASE \
                                    WHEN api_message.sender_id = %s THEN 1 \
                                    ELSE 0 \
                                END AS is_author, \
                                CASE \
                                    WHEN api_message.sender_role = %s THEN 'member_group' \
                                    WHEN api_message.sender_role = %s THEN 'coach_group' \
                                    ELSE 'admin_group' \
                                END AS sender_role, \
                                api_message.id, \
                                CASE \
                                    WHEN api_message.is_read = true THEN 4 \
                                    ELSE 2 \
                                END AS status, \
                                api_message.message_type \
                            FROM api_message \
                            INNER JOIN auth_user ON api_message.sender_id = auth_user.id \
                            WHERE api_message.chat_thread_id = %s"
                % (current_user.id, member_role, coach_role, chat_thread.id)
            )
            query += time_condition + " ORDER BY api_message.created_at"
            cursor.execute(query)
            row = cursor.fetchall()
        return row

    def get_my_students(self, coach):
        my_student_ids = StudentsOfCoach.objects.filter(coach=coach).values_list(
            "member_id", flat=True
        )
        queryset = ChatThread.objects.filter(user_id__in=my_student_ids).order_by(
            "-updated_at"
        )
        data = ChatThreadDetailSerializer(queryset, many=True).data
        return data

    def count_unread_message(self, chat_thread, current_user):
        with connection.cursor() as cursor:
            all_roles = self.get_sender_role()
            member_role = all_roles.get(settings.GROUP_NAME["MEMBER"])

            current_user_role = self.get_current_user_role(current_user)
            where_condition = (
                "api_message.chat_thread_id = %s AND api_message.is_read = false"
                % (chat_thread.id)
            )

            if current_user_role == settings.GROUP_NAME["MEMBER"]:
                where_condition += " AND api_message.sender_id != %s" % (
                    current_user.id
                )
            elif current_user_role == settings.GROUP_NAME["COACH"]:
                where_condition += " AND api_message.sender_role = %s" % (member_role)

            query = (
                "SELECT \
                        COUNT(id)\
                    FROM api_message \
                    WHERE "
                + where_condition
            )

            cursor.execute(query)
            row = cursor.fetchone()[0]

        return row

    def mark_all_read(self, chat_thread, current_user):
        with connection.cursor() as cursor:
            all_roles = self.get_sender_role()
            member_role = all_roles.get(settings.GROUP_NAME["MEMBER"])

            current_user_role = self.get_current_user_role(current_user)
            where_condition = "api_message.chat_thread_id = %s" % (chat_thread.id)

            if current_user_role == settings.GROUP_NAME["MEMBER"]:
                where_condition += " AND api_message.sender_id != %s" % (
                    current_user.id
                )
            elif current_user_role == settings.GROUP_NAME["COACH"]:
                where_condition += " AND api_message.sender_role = %s" % (member_role)

            query = (
                "UPDATE api_message \
                    SET is_read = true, is_notified = true \
                    WHERE "
                + where_condition
            )

            cursor.execute(query)
        return True

    def get_most_recent_chat(self, current_user):
        my_student_ids = StudentsOfCoach.objects.filter(coach=current_user).values_list(
            "member_id", flat=True
        )
        queryset = (
            ChatThread.objects.filter(user_id__in=my_student_ids)
            .order_by("-updated_at")
            .first()
        )
        return queryset

    def mark_all_notified(self, chat_thread, message_ids):
        with connection.cursor() as cursor:
            where_condition = (
                "api_message.chat_thread_id = %s \
                AND api_message.is_notified = false \
                AND api_message.id IN (%s)"
                % (chat_thread.id, ", ".join(str(i) for i in message_ids))
            )

            query = (
                "UPDATE api_message \
                    SET is_notified = true \
                    WHERE "
                + where_condition
            )

            cursor.execute(query)
        return True

    def count_message_unread_within_time(self, chat_thread, sender_role, time):
        with connection.cursor() as cursor:
            all_roles = self.get_sender_role()
            _sender_role = all_roles.get(sender_role)

            where_condition = (
                "api_message.chat_thread_id = %s \
                AND api_message.sender_role = %s\
                AND api_message.is_read = false \
                AND api_message.is_notified = false \
                AND api_message.created_at <= '%s'"
                % (chat_thread.id, _sender_role, time)
            )

            query = (
                "SELECT \
                        id, content\
                    FROM api_message \
                    WHERE "
                + where_condition
            )

            cursor.execute(query)
            count = cursor.rowcount
            row = cursor.fetchall()

        return count, row

    def get_all_coaches_of_chat_thread(self, chat_thread: ChatThread):
        return StudentsOfCoach.objects.filter(member=chat_thread.user)

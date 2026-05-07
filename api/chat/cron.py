from django.utils.timezone import now
from django.conf import settings

from api.chat.services.chat_thread_service import ChatThreadService
from api.models import ChatThread, Message
import logging
from api.zapply_lib import send_email_via_zapply
import datetime

logger = logging.getLogger(__name__)


class SendMailUnreadMessageJob:
    def __init__(self) -> None:
        self._chat_thread_service = ChatThreadService()
        self._error_items = []

    def _send_mail_notification_to_coach(
        self, name="", message_text="", url="", emails=[]
    ):
        send_admin_emails = (
            settings.ADMIN_EMAILS_LIST.split("|") if settings.ADMIN_EMAILS_LIST else []
        )
        send_data = {
            "template": "new-coach-message",
            "to": [*send_admin_emails, *emails],
            "data": {
                "name": name,
                "message_text": message_text,
                "link": url,
            },
        }
        send_mail_zapply = send_email_via_zapply(send_data, "email_lead_template")
        print("=> send_mail_zapply", send_mail_zapply)

    def _send_mail_notification_to_student(self, message_text="", url="", user=None):
        
        send_data = {
            "id": user.profile.token_lead,
            "template": "new-student-message",
            "message_text": message_text,
            "link": url,
        }
        send_mail_zapply = send_email_via_zapply(send_data)
        print("=> send_mail_zapply", send_mail_zapply)

    def _get_items(self):
        """Get items
        Get ChatThread has updated within 1 days to check has this ChatThread has message that coach unread
        Returns:
            _type: list ChatThread
        """
        message_unnotified = Message.objects.filter(is_notified=False)
        chat_thread_ids = set(
            message_unnotified.values_list("chat_thread_id", flat=True)
        )
        queryset = ChatThread.objects.filter(id__in=chat_thread_ids)
        return queryset, chat_thread_ids

    def _item_handler(self, item: ChatThread):
        try:
            print(
                "[{0}] - SendMailUnreadMessageJob _item_handler id={1}, user={2}".format(
                    now(), item.id, item.user.email
                )
            )
            last_3_minutes = now() - datetime.timedelta(minutes=3)
            count_message_unread_of_coach = (
                self._chat_thread_service.count_message_unread_within_time(
                    chat_thread=item,
                    sender_role=settings.GROUP_NAME["MEMBER"],
                    time=str(last_3_minutes),
                )
            )

            count_message_unread_of_student = (
                self._chat_thread_service.count_message_unread_within_time(
                    chat_thread=item,
                    sender_role=settings.GROUP_NAME["COACH"],
                    time=str(last_3_minutes),
                )
            )

            # If coach has message unread, mark all notified and send mail
            if count_message_unread_of_coach[0] > 0:
                # Mark all message notified
                message_ids = list(
                    map(lambda item: item[0], count_message_unread_of_coach[1])
                )
                print("message_ids: ", (message_ids))
                self._chat_thread_service.mark_all_notified(
                    item, message_ids=message_ids
                )
                # Send mail
                coach_of_student = (
                    self._chat_thread_service.get_all_coaches_of_chat_thread(item)
                )
                send_coach_emails = [
                    "%s <%s>" % (coach.coach.get_full_name(), coach.coach.email)
                    for coach in coach_of_student
                ]
                url = "{base_url}/chat/{uuid}".format(
                    base_url=settings.FRONTEND_SITE_URL, uuid=item.uuid
                )
                name = item.user.get_full_name()
                for message in count_message_unread_of_coach[1]:
                    self._send_mail_notification_to_coach(
                        name=name,
                        url=url,
                        message_text=message[1],
                        emails=send_coach_emails,
                    )
                print(
                    "[{0}] - SendMailUnreadMessageJob _item_handler id={1}, coach has {2} message unread".format(
                        now(), item.id, count_message_unread_of_coach[0]
                    )
                )

            # If coach has message unread, mark all notified and send mail

            if count_message_unread_of_student[0] > 0:
                # Mark all message notified
                message_ids = list(
                    map(lambda item: item[0], count_message_unread_of_student[1])
                )
                print("message_ids: ", (message_ids))
                self._chat_thread_service.mark_all_notified(
                    item, message_ids=message_ids
                )
                # Send mail

                url = "{base_url}/chat/{uuid}".format(
                    base_url=settings.FRONTEND_SITE_URL, uuid=item.uuid
                )

                for message in count_message_unread_of_student[1]:
                    self._send_mail_notification_to_student(
                        url=url, message_text=message[1], user=item.user
                    )
                print(
                    "[{0}] - SendMailUnreadMessageJob _item_handler id={1}, user={2} has {3} message unread".format(
                        now(),
                        item.id,
                        item.user.email,
                        count_message_unread_of_student[0],
                    )
                )

        except Exception as e:
            print(e)
            self._error_items.append(item.id)
            print(
                "[{0}] - SendMailUnreadMessageJob _item_handler error id={1}".format(
                    now(), item.id
                )
            )

    # Public method
    def handle(self):
        items, chat_thread_ids = self._get_items()
        if len(items) == 0:
            return
        print("=====================================================")
        print("[{0}] - SendMailUnreadMessageJob START".format(now()))
        for item in items:
            self._item_handler(item)
        print(
            "[{0}] - SendMailUnreadMessageJob END items={1}::::ERROR items={2}".format(
                now(), list(chat_thread_ids), list(self._error_items)
            )
        )


# Do job
def send_mail_unread_message_job():
    service = SendMailUnreadMessageJob()
    service.handle()

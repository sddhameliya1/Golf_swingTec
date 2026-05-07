from django.utils.timezone import now
from django.shortcuts import render
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User, Group, Permission
from django.db.models import Q
from api.models import PracticeMembership, LessonMembership, PaymentLog
from collections import OrderedDict
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.pagination import PageNumberPagination
from rest_framework import viewsets

from .serializers import PracticeMembershipSerializer, LessonMembershipSerializer, PaymentLogSerializer
from api import status_http
from api.paypal_lib import AdaptivePayments_Preapproval
from golf_swings.models import GolfSwingPaymentItem, GolfSwingPaymentLog

@api_view(['GET'])
@permission_classes([IsAuthenticated, ])
def get_practice_membership_list(request):
    if request.method == 'GET':
        query_list = PracticeMembership.objects.all()
        serializer_query_list = PracticeMembershipSerializer(query_list, many=True)
        return Response(serializer_query_list.data, status=status.HTTP_200_OK)            
    return Response({'detail': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)  



@api_view(['GET'])
@permission_classes([IsAuthenticated, ])
def get_lesson_membership_list(request):
    if request.method == 'GET':
        query_list = LessonMembership.objects.all()
        serializer_query_list = LessonMembershipSerializer(query_list, many=True)
        return Response(serializer_query_list.data, status=status.HTTP_200_OK)            
    return Response({'detail': 'Bad request'}, status=status.HTTP_400_BAD_REQUEST)  


# host/api/payments/paypal-webhook/
@api_view(['POST'])
def payment_paypal(request):
    if request.method == 'POST':
        event_type = request.data['event_type']
        resource_id = request.data['resource']['id']
        payments_fails = ['BILLING.SUBSCRIPTION.EXPIRED', 'BILLING.SUBSCRIPTION.PAYMENT.FAILED']
        if event_type and resource_id and event_type in payments_fails:
            payment_logs = PaymentLog.objects.filter(paypal_log__unaccent__icontains=resource_id)
            if len(payment_logs) > 0:
                payment_logs[0].ended_at = now
                payment_logs[0].save()
                # save free_expiration_date
                payment_logs[0].user_id.profile.free_expiration_date = now
                payment_logs[0].user_id.profile.save()
    return


class PaymentLogsViewSet(viewsets.ModelViewSet):
    # queryset = PaymentLog.objects.all()
    serializer_class = PaymentLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PaymentLog.objects.filter(user_id=self.request.user).order_by('-created_at')

    @action(methods=["POST"], detail=False, url_path="create_adaptive_payments", url_name="create_adaptive_payments")
    def create_adaptive_payments(self, request, *args, **kwargs):
        current_user = request.user
        check_user_membership_first_time = GolfSwingPaymentLog.get_membership_logs(current_user).count()
        if check_user_membership_first_time > 0: # check user membership first time
            return Response({'detail': 'User not is first time membership'}, status=status.HTTP_404_NOT_FOUND)
        
        payment_item_id = request.data.get('payment_item')
        if payment_item_id:
            try:
                payment_item = GolfSwingPaymentItem.objects.get(pk=payment_item_id)
                create_preapproval = AdaptivePayments_Preapproval(payment_item)
                if 'preapprovalKey' in create_preapproval:
                    ## create payment log with preapproval_key
                    # old_payment_log = GolfSwingPaymentLog.objects.filter(user=current_user).first()
                    # if old_payment_log is not None:
                    #     old_payment_log.payment_type = payment_item
                    #     old_payment_log.save()
                    # else:
                    #     GolfSwingPaymentLog.objects.create(
                    #         user=current_user,
                    #         payment_type=payment_item,
                    #     )

                    resp_data = {
                        'preapprovalKey': create_preapproval['preapprovalKey']
                    }
                    return Response(resp_data, status=status.HTTP_200_OK)
            except GolfSwingPaymentItem.DoesNotExist:
                return Response({'detail': 'Payment Item Not Found'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'detail': 'Payment Item Not Found'}, status=status.HTTP_404_NOT_FOUND)

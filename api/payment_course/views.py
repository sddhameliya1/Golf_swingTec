from django.utils.timezone import now
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User, Group, Permission
from api.models import PaymentLogVideoCourse, VideoCoursePrice
from rest_framework import viewsets

from .serializers import  PaymentLogVideoCourseSerializer, VideoCoursePriceSerializer
from api import status_http

class PaymentLogVideoCourseViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentLogVideoCourseSerializer
    permission_classes = [IsAuthenticated]

    def list(self, request, *args, **kwargs):
        try:
            queryset = PaymentLogVideoCourse.objects.filter(user=self.request.user).order_by('-created_at')
            serializer = PaymentLogVideoCourseSerializer(queryset, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            print("Exception Payment Log Video Course ViewSet: ", e)
            return Response({'data':"Bad Request"}, status=status.HTTP_400_BAD_REQUEST)
        

class VideoCoursePriceViewSet(viewsets.ModelViewSet):
    serializer_class = VideoCoursePriceSerializer
    permission_classes = [IsAuthenticated]

    def list(self, request, *args, **kwargs):
        try:
            queryset = VideoCoursePrice.objects.all().first()
            serializer = VideoCoursePriceSerializer(queryset)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            print("Exception Video Course Price ViewSet: ", e)
            return Response({'data':"Bad Request"}, status=status.HTTP_400_BAD_REQUEST)
    
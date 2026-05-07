from django.utils.timezone import now
from django.db import models
from django.db.models import F
from django.contrib.auth.models import User, Group, Permission
from django.core.validators import EmailValidator
from django.utils.crypto import get_random_string
from django.db.models import Q
from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from django.core.mail import send_mail, EmailMessage
from django.template.loader import render_to_string
from django.utils.timezone import now, timedelta
from dateutil.relativedelta import relativedelta
from django.conf import settings
from .zapply_lib import create_profile_via_zapply, send_email_via_zapply, update_profile_via_zapply, find_leads_by_email_json
from .models import Profile, Country, PaymentLog, StudentsOfCoach
from django.contrib.auth.models import Group
from golf_swings.models import GolfSwingTokenType, GolfSwingToken, GolfSwingPaymentItem
from api.chat.services.chat_thread_service import ChatThreadService
from api.chat.serializers import ChatThreadDetailSerializer

class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = ['id', 'name']


def _is_token_valid(self, access_token):
    try:
        access_token = AccessToken(access_token)
        user_id = access_token['user_id']
        user = User.objects.get(id=user_id)
        return True
    except:
        return False

# User ================================================================


class PaymentLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentLog
        fields = ["id", "practice_membership_id", "lesson_membership_id",
                  "started_at", "ended_at", "paid_at", "paid"]


class ProfileSerializer(serializers.ModelSerializer):
    payment_log_practice = PaymentLogSerializer(required=False)
    payment_log_lesson = PaymentLogSerializer(required=False)
    country = CountrySerializer(source='country_id', required=False)
    golf_swing_token = serializers.SerializerMethodField()
    golf_swing_tokens = serializers.SerializerMethodField()
    chat_thread = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        fields = [
            'country_id',
            'invited',
            'country',
            'state',
            'city',
            'address',
            'post_code',
            'handicap',
            'birthday',
            'gender',
            'phone',
            'payment_log_practice',
            'payment_log_lesson',
            'free_expiration_date',
            'golf_swing_token',
            'golf_swing_tokens',
            'stripe_customer_id',
            'user_type',
            'chat_thread'
        ]
    
    def get_golf_swing_token(self, obj):
        return GolfSwingToken.available_token(obj.user).distinct().count()

    def get_golf_swing_tokens(self, obj):
        data = GolfSwingTokenType.objects.all()
        data = data.values('id', 'name', 'visible', 'is_free', 'add_only_first_time', 'default_price')
        for item in data:
            _available_query = GolfSwingToken.available_token(obj.user).filter(
                    Q(token_type__id=item['id'])
                )
            item['available'] = _available_query.distinct().count()

        return data
    
     # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False
    
    def get_chat_thread(self, obj):
        groups = obj.user.groups.values_list('name', flat = True)
        chat_thread_service = ChatThreadService()
        if settings.GROUP_NAME['MEMBER'] in groups and self._current_user():
            instance = chat_thread_service.get_chat_thread_by_user(obj.user)
            data = ChatThreadDetailSerializer(instance).data
            data["unread_message"] = chat_thread_service.count_unread_message(instance, self._current_user())
            return data
        return None


class UpdateProfileSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    profile = ProfileSerializer(required=False)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'profile']
        extra_kwargs = {
            'email': {'validators': [EmailValidator]},
        }

     # Get current user login
    def _current_user(self):
        request = self.context.get('request', None)
        if request:
            return request.user
        return False

    def is_email_exist(self):
        current_user = self._current_user()
        email = self.validated_data['email'].lower()
        if User.objects.filter(email=email).exclude(id=current_user.id).exists():
            return True
        return False

    def save(self):
        # user = User.objects.get(email=self.validated_data['email'])

        try:
            user = self._current_user()
            _email = self.validated_data['email'].lower()
            # user = User.objects.get(id=current_user)
            # call CRM
            update_profile_zapply = update_profile_via_zapply(
                self.validated_data, user.profile.token_lead)
            if 'result' in update_profile_zapply and update_profile_zapply['result'] == True:
                # update user
                user.email = _email
                user.username = _email
                user.first_name = self.validated_data['first_name']
                user.last_name = self.validated_data['last_name']
                user.save()
                # update profile
                try:
                    profile_data = self.validated_data['profile']
                    profile = Profile.objects.get(user=user)
                    profile.country_id = profile_data['country_id']
                    profile.state = profile_data['state']
                    profile.city = profile_data['city']
                    profile.address = profile_data['address']
                    profile.post_code = profile_data['post_code']
                    profile.handicap = profile_data['handicap']
                    profile.birthday = profile_data['birthday']
                    profile.gender = profile_data['gender']
                    profile.phone = profile_data['phone']
                    profile.save()
                except:
                    pass

        except:
            pass
        return user


class ChangePasswordSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        style={'input_type': 'password'}, write_only=True)
    old_password = serializers.CharField(
        style={'input_type': 'password'}, write_only=True)

    class Meta:
        model = User
        fields = ['email', 'password', 'old_password']
        extra_kwargs = {
            'password': {'write_only': True},
            'old_password': {'write_only': True},
            'email': {'validators': [EmailValidator]},
        }

    def validate(self, data):
        if len(data['old_password']) < 5:
            raise serializers.ValidationError(
                {'message': 'Password must be at least 5 characters.'})
        if len(data['password']) < 5:
            raise serializers.ValidationError(
                {'message': 'Password must be at least 5 characters.'})
        return data

    def old_password_validate(self):
        user = User.objects.get(email=self.validated_data['email'])
        if not user.check_password(self.validated_data['old_password']):
            return False
        return True

    def update(self):
        user = User.objects.get(email=self.validated_data['email'])
        password = self.validated_data['password']

        user.set_password(password)
        user.save()
        return user

# Authentication ================================================================


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ('name',)


class GroupSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True)

    class Meta:
        model = Group
        fields = ('name', 'permissions', )


class ResetPasswordSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=False)
    access_token = serializers.CharField()

    class Meta:
        model = User
        fields = ['email', 'password', 'access_token']
        extra_kwargs = {
            'password': {'write_only': True},
            'email': {'validators': [EmailValidator]},
        }

    def validate(self, data):
        if len(data['password']) < 5:
            raise serializers.ValidationError(
                {'message': 'Password must be at least 5 characters.'})
        return data

    def is_token_valid(self):
        # return _is_token_valid(self, self.validated_data['access_token'])
        try:
            access_token = self.validated_data['access_token']
            _access_token = AccessToken(access_token)
            user_id = _access_token['user_id']
            user = User.objects.get(id=user_id)
            if user.profile.forgot_password_token and access_token == user.profile.forgot_password_token:
                return True
            else:
                return False
        except:
            return False

    def change_password(self):
        # user = User.objects.get(email=self.validated_data['email'])
        access_token = self.validated_data['access_token']
        _access_token = AccessToken(access_token)
        user_id = _access_token['user_id']
        user = User.objects.get(id=user_id)
        password = self.validated_data['password']
        user.set_password(password)
        user.save()
        user.profile.forgot_password_token = None
        user.profile.save()
        return user


class CreateAccessTokenSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ['email']
        extra_kwargs = {
            'email': {'validators': [EmailValidator]},
        }

    def is_account_active(self):
        try:
            user = User.objects.get(
                email=self.validated_data['email'], is_active=True)
            return True
        except:
            return False

    def is_email_exist(self):
        try:
            user = User.objects.get(email=self.validated_data['email'])
            return True
        except:
            return False

    def get_user(self):
        try:
            return User.objects.get(email=self.validated_data['email'])
        except:
            return None


class ActiveAccountSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ['email']
        extra_kwargs = {
            'email': {'validators': [EmailValidator]},
        }

    def is_account_active(self):
        try:
            user = User.objects.get(
                email=self.validated_data['email'], is_active=True)
            return True
        except:
            return False

    def is_email_exist(self):
        try:
            user = User.objects.get(email=self.validated_data['email'])
            return True
        except:
            return False

    def save(self):
        user = User.objects.get(email=self.validated_data['email'])
        user.is_active = True
        user.save()
        return user

    def is_token_valid(self, access_token):
        return _is_token_valid(self, access_token)


class ResendActivationLinkSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ['email']
        extra_kwargs = {
            'email': {'validators': [EmailValidator]},
        }

    def is_account_active(self):
        try:
            user = User.objects.get(
                email=self.validated_data['email'], is_active=True)
            return True
        except:
            return False

    def is_email_exist(self):
        try:
            user = User.objects.get(email=self.validated_data['email'])
            return True
        except:
            return False

    def send_mail(self):
        user = User.objects.get(email=self.validated_data['email'])
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        link_active = settings.FRONTEND_SITE_URL_ACTIVE_ACCOUNT + \
            ''.join(access_token)
        print(link_active)
        message = render_to_string(
            'api/mail/resend_link_active_account.html', {'link_active': link_active})
        # send = EmailMessage('CRUD-Templage', message,
        #                     from_email=settings.EMAIL_FROM, to=[self.validated_data['email']])
        # send.content_subtype = 'html'
        # send.send()

        # send mail via zapply
        send_mail_zapply = send_email_via_zapply({
            "id": user.profile.token_lead,
            "template": message
        })
        print(send_mail_zapply)

        return True


class ForgotPasswordSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ['email']
        extra_kwargs = {
            'email': {'validators': [EmailValidator]},
        }

    def active_account(self):
        try:
            user = User.objects.get(email=self.validated_data['email'])
            if user.is_active is False:
                user.is_active = True
                user.save()
        except:
            pass

    def is_account_active(self):
        try:
            user = User.objects.get(
                email=self.validated_data['email'], is_active=True)
            return True
        except:
            return False

    def is_email_exist(self):
        try:
            user = User.objects.get(email=self.validated_data['email'])
            return True
        except:
            return False

    def send_mail(self):
        user = User.objects.get(email=self.validated_data['email'])
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        
        try:
            user.profile.forgot_password_token = access_token
            user.profile.save()
        except User.profile.RelatedObjectDoesNotExist:
            profile = Profile(user=user, forgot_password_token=access_token)
            # Create CRM
            create_profile_zapply_data = {
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
                'profile': {}
            }
            create_profile_zapply = create_profile_via_zapply(create_profile_zapply_data)
            if 'result' in create_profile_zapply and create_profile_zapply['result']:
                profile.token_lead = create_profile_zapply['token']
            profile.save()

        # user.profile.forgot_password_token = access_token
        # user.profile.save()
        link_active = settings.FRONTEND_SITE_URL_RESET_PASSWORD + \
            ''.join(access_token)
        # message = render_to_string('api/mail/forgot_password.html', {'link_active': link_active})

        send_mail_zapply = send_email_via_zapply({
            "id": user.profile.token_lead,
            "template": 'password-reset',
            "password_reset_url": link_active
        })
        return send_mail_zapply and send_mail_zapply['result'] == True

        # send = EmailMessage('CRUD-Templage', message,
        #                     from_email=settings.EMAIL_FROM, to=[self.validated_data['email']])
        # send.content_subtype = 'html'
        # send.send()
        #


class RegistrationSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    inviteEmail = serializers.EmailField(required=False)
    inviteBy = serializers.EmailField(required=False)
    profile = ProfileSerializer(required=False)

    class Meta:
        model = User
        fields = ['email', 'password', 'first_name', 'last_name',
                  'profile', 'inviteEmail', 'inviteBy']  # 'username',
        extra_kwargs = {
            'password': {'write_only': True},
            'email': {'validators': [EmailValidator]},
        }

    def is_email_exist(self):
        try:
            _email = self.validated_data['email'].lower() if 'email' in self.validated_data else None
            _inviteEmail = self.validated_data['inviteEmail'].lower() if 'inviteEmail' in self.validated_data else None
            try:
                user = User.objects.filter(email=_email).first()
                if user.is_active == True:
                    return 'Invitation has expired or you have already used it'
                if 'inviteEmail' in self.validated_data and 'inviteBy' in self.validated_data and _inviteEmail == _email:
                    inviteBy = self.validated_data['inviteBy']
                    try:
                        StudentsOfCoach.objects.filter(coach__email=inviteBy, member__email=_inviteEmail).first()
                        return False
                    except:
                        return 'Email exist!'
                return 'Email exist!'
            except User.DoesNotExist:
                return False
        except:
            return False

    def save(self):
        _email = self.validated_data['email'].lower()
        _first_name = self.validated_data['first_name']
        _last_name = self.validated_data['last_name']
        if 'inviteEmail' in self.validated_data:
            _inviteEmail = self.validated_data['inviteEmail'].lower()
            user = User.objects.get(email=_inviteEmail)
            user.email = _email
            user.username = _email
            user.first_name = _first_name
            user.last_name = _last_name
            user.save()
        else:
            user = User.objects.create(
                email=_email,
                username=_email,
                first_name=_first_name,
                last_name=_last_name
            )
        password = self.validated_data['password']

        # validate password
        if len(password) < 6:
            raise serializers.ValidationError({'password': 'Password must be at least 5 characters.'})

        # get or create profile
        if 'inviteEmail' in self.validated_data:
            profile = Profile.objects.get(user=user)
            profile_zapply_token = profile.token_lead
            
            # Update profile invited
            profile.invited = False
            profile.save()
            # call CRM Update profile
            update_profile_via_zapply(self.validated_data, profile_zapply_token)
        else:
            # check CRM email exist
            _find_leads_by_email = find_leads_by_email_json(_email)
            if 'result' in _find_leads_by_email and _find_leads_by_email['leads'] and len(_find_leads_by_email['leads']) > 0:
                profile_zapply_token = _find_leads_by_email['leads'][0]
            else:
                # call CRM Create profile
                create_profile_zapply_data = {
                    'first_name': _first_name,
                    'last_name': _last_name,
                    'email': _email,
                    'profile': {}
                }
                create_profile_zapply = create_profile_via_zapply(create_profile_zapply_data)
                if 'result' in create_profile_zapply and create_profile_zapply['result']:
                    # create profile
                    profile_zapply_token = create_profile_zapply['token']
                    
            # Create profile
            profile_data = self.validated_data['profile']
            profile = Profile.objects.create(
                user=user,
                phone=profile_data.get('phone', ''),
                token_lead=profile_zapply_token
            )

            # add user to group -- default is member
            member_group = Group.objects.get(
                name=settings.GROUP_NAME['MEMBER'])
            member_group.user_set.add(user)

        # save user
        user.set_password(password)
        user.is_active = True
        user.is_staff = False
        user.save()
        
        # # send mail via zapply
        send_data = {
            "id": profile_zapply_token,
            "template": "lead-welcome"
        }
        send_mail_zapply = send_email_via_zapply(send_data)
        
        
        #========
        #### give all new users one free token that is not expiring - free game assessment token
        # So the free token should be given to all users right after the registration now and we should make 
        # it expiration the same as for other on-demand tokens (it was 2 or 3 years form the memory)
        token_type = GolfSwingTokenType.objects.filter(add_only_first_time=True).first()
        valid_till = now() + relativedelta(years=3) # 3 years
        GolfSwingToken.objects.create(
            user=user, 
            valid_till=valid_till,
            token_type=token_type
        )
        #========

        return user


class MySimpleJWTSerializer(TokenObtainPairSerializer):

    # @classmethod
    # def get_token(cls, user):
    #     token = super().get_token(user)
    #     user_obj = User.objects.get(username=user)
    #     #
    #     token['email'] = user_obj.email
    #     token['first_name'] = user_obj.first_name
    #     token['last_name'] = user_obj.last_name
    #
    # groups = Group.objects.filter(user=user_obj)
    # roles = ''
    # for g in groups:
    #     roles += g.name + ';'
    # token['roles'] = roles
    # return token

    def validate(self, attrs):
        credentials = {
            'username': '',
            'password': attrs.get("password")
        }
        user_obj = (
            User.objects.filter(email__iexact=attrs.get("username")).first()
            or User.objects.filter(username__iexact=attrs.get("username")).first()
        )
        
        if user_obj:
            credentials['username'] = user_obj.username

        return super().validate(credentials)


class MyTokenObtainPairView(TokenObtainPairView):
    serializer_class = MySimpleJWTSerializer

# laulv ===========================================

# laulv end
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q
import logging

logger = logging.getLogger(__name__)

class EmailOrUsernameModelBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        try:
            user = UserModel.objects.get(
                Q(username=username) | Q(email=username) | Q(phone_number=username)
            )
            if user.check_password(password):
                # Log login attempt
                logger.info(f"User {user.username} authenticated successfully from IP: {self.get_client_ip(request)}")
                return user
            else:
                logger.warning(f"Failed login attempt for user: {username} from IP: {self.get_client_ip(request)}")
        except UserModel.DoesNotExist:
            logger.warning(f"Login attempt for non-existent user: {username} from IP: {self.get_client_ip(request)}")
            return None

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
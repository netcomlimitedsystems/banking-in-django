from django.utils import timezone
from django.contrib.auth import logout
import logging

logger = logging.getLogger(__name__)

class SecurityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            self.check_session_security(request)
        
        response = self.get_response(request)
        return response

    def check_session_security(self, request):
        # Check if user should be logged out due to inactivity
        last_activity = request.session.get('last_activity')
        if last_activity:
            idle_time = timezone.now() - last_activity
            if idle_time.total_seconds() > 1800:  # 30 minutes
                logger.warning(f"Auto-logging out user {request.user.username} due to inactivity")
                logout(request)
                return
        
        request.session['last_activity'] = timezone.now()

class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        if request.user.is_authenticated and request.method in ['POST', 'PUT', 'DELETE']:
            self.log_sensitive_actions(request, response)
        
        return response

    def log_sensitive_actions(self, request, response):
        user = request.user.username
        action = f"{request.method} {request.path}"
        ip = self.get_client_ip(request)
        
        logger.info(f"AUDIT: User={user}, Action={action}, IP={ip}, Status={response.status_code}")

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
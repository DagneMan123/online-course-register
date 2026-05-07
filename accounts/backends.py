from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model

CustomUser = get_user_model()


class UsernameBackend(ModelBackend):
    """
    Custom authentication backend that uses username for Django admin
    while the main login page uses email
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        """Authenticate using username"""
        try:
            user = CustomUser.objects.get(username=username)
        except CustomUser.DoesNotExist:
            return None
        
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
    
    def get_user(self, user_id):
        """Get user by ID"""
        try:
            return CustomUser.objects.get(pk=user_id)
        except CustomUser.DoesNotExist:
            return None

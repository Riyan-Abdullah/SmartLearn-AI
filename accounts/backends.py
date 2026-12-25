"""
Custom authentication backend allowing sign-in with either username or email.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q

UserModel = get_user_model()


class UsernameOrEmailBackend(ModelBackend):
    """
    Authenticate users using either their username or email address.

    Performs case-insensitive lookup on email and username and executes the
    password hasher even when no user matches to reduce timing differences.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        identifier = username or kwargs.get("identifier") or kwargs.get(UserModel.USERNAME_FIELD)
        if not identifier or password is None:
            return None

        identifier = identifier.strip()
        if not identifier:
            return None

        try:
            user = UserModel.objects.get(
                Q(username__iexact=identifier) | Q(email__iexact=identifier)
            )
        except UserModel.DoesNotExist:
            # Run default password hasher once to mitigate timing attacks
            UserModel().set_password(password)
            return None
        except UserModel.MultipleObjectsReturned:
            # Fall back to exact username match if ever needed
            user = (
                UserModel.objects.filter(username=identifier).first()
                or UserModel.objects.filter(email__iexact=identifier).first()
            )
            if user is None:
                return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None

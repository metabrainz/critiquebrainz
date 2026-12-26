from flask import current_app
from flask_login import UserMixin, AnonymousUserMixin


class AdminMixin(UserMixin):
    """Allows a method to check if the current user is admin."""

    def is_admin(self):
        return self.is_moderator



class AnonymousUser(AnonymousUserMixin):

    @staticmethod
    def is_admin():
        return False

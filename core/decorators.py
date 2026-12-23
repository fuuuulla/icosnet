
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def role_requis(role):
    """Vérifie que l'utilisateur connecté possède le rôle requis."""

    def decorateur(vue):
        @login_required
        @wraps(vue)
        def enveloppe(request, *args, **kwargs):
            if request.user.role != role:
                raise PermissionDenied

            return vue(request, *args, **kwargs)

        return enveloppe

    return decorateur

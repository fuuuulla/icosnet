# vue de connexion fournie par Django.
from django.contrib.auth.views import LoginView

from .forms import ConnexionForm


class ConnexionView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = ConnexionForm
    redirect_authenticated_user = True
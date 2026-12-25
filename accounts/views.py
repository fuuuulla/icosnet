from django.contrib.auth import logout
from django.shortcuts import redirect
from django.core.exceptions import NON_FIELD_ERRORS
# pour afficher msg de secces apres le changement de mot de passe
from django.contrib import messages
from django.contrib.auth.views import (
    LoginView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetView,
)
from django.urls import reverse_lazy

from . import securite
from .forms import ConnexionForm


class ConnexionView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = ConnexionForm
    redirect_authenticated_user = True

    def _page_bloquee(self, secondes):
        # Formulaire vide : on n'essaie surtout pas de s'authentifier pendant le blocage
        form = self.authentication_form(request=self.request)
        return self.render_to_response(self.get_context_data(form=form, bloque=secondes))

    def post(self, request, *args, **kwargs):
        reste = securite.secondes_restantes(request.POST.get("username", ""))
        if reste:
            return self._page_bloquee(reste)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        securite.reinitialiser(form.cleaned_data["username"])
        return super().form_valid(form)

    def form_invalid(self, form):
        email = form.data.get("username", "")
        # Un compte suspendu/en attente avec le bon mot de passe n'est pas un échec
        if not form.has_error(NON_FIELD_ERRORS, code="compte_bloque"):
            securite.enregistrer_echec(email)
            reste = securite.secondes_restantes(email)
            if reste:
                return self._page_bloquee(reste)
        return super().form_invalid(form)
    
class ChangementMotDePasseView(PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:login")

    def form_valid(self, form):
        utilisateur = form.save()  # enregistre le nouveau mot de passe
        utilisateur.doit_changer_mot_de_passe = False
        utilisateur.save(update_fields=["doit_changer_mot_de_passe"])

        logout(self.request)  # on ferme la session par sécurité
        messages.success(
            self.request,
            "Votre mot de passe a été modifié. Connectez-vous avec votre nouveau mot de passe.",
        )
        return redirect(self.get_success_url())
    
class MotDePasseOublieView(PasswordResetView):
    template_name = "accounts/password_reset_form.html"
    email_template_name = "accounts/emails/password_reset_email.txt"
    subject_template_name = "accounts/emails/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class NouveauMotDePasseView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")

    def form_valid(self, form):
        response = super().form_valid(form)
        # La personne vient de choisir elle-même son mot de passe : plus de changement forcé
        self.user.doit_changer_mot_de_passe = False
        self.user.save(update_fields=["doit_changer_mot_de_passe"])
        return response
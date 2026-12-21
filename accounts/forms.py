from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import Utilisateur

# pour creer un utilisateur 
class UtilisateurCreationForm(UserCreationForm):
    class Meta:
        model = Utilisateur
        fields = ("email", "nom", "prenom", "role")

# pour modifier un utilisateur existant
class UtilisateurChangeForm(UserChangeForm):
    class Meta:
        model = Utilisateur
        fields = "__all__"
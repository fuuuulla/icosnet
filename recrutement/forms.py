
from django import forms

from .models import DemandeStage, ProjetStage, SessionStage
from .validators import valider_cv
from accounts.models import Encadrant


CHAMP = (
    "mt-1.5 w-full rounded-md border border-line bg-white px-4 py-3 text-ink "
    "focus:border-brand focus:outline-2 focus:outline-brand"
)

CHAMP_PROJET = (
    "mt-2 w-full rounded-xl border border-slate-200 bg-white "
    "px-4 py-3.5 text-sm font-medium text-slate-800 "
    "placeholder:text-slate-400 shadow-sm "
    "transition duration-200 "
    "hover:border-blue-300 "
    "focus:border-blue-500 focus:outline-none focus:ring-4 focus:ring-blue-500/10 "
    "dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 "
    "dark:placeholder:text-slate-500 "
    "dark:focus:border-blue-400 dark:focus:ring-blue-400/10"
)

FICHIER = (
    CHAMP + " file:me-3 file:rounded-md file:border-0 file:bg-brand-soft "
    "file:px-3 file:py-1.5 file:text-sm file:font-semibold file:text-brand"
)


class DemandeForm(forms.Form):
    nom = forms.CharField(max_length=100, label="Nom")
    prenom = forms.CharField(max_length=100, label="Prénom")
    email = forms.EmailField(label="Adresse e-mail")

    informations_academiques = forms.CharField(
        label="Informations académiques",
        widget=forms.Textarea(attrs={"rows": 4})
    )

    competences = forms.CharField(
        label="Profil et compétences clés",
        widget=forms.Textarea(attrs={"rows": 4})
    )

    cv = forms.FileField(
        label="CV",
        validators=[valider_cv],
        widget=forms.FileInput(attrs={"accept": "application/pdf,.pdf"}),
        error_messages={"required": "Le CV est obligatoire."},
    )

    voeu1 = forms.ModelChoiceField(
        queryset=ProjetStage.objects.none(),
        label="Vœu 1",
        empty_label="Choisir un projet",
        error_messages={"required": "Choisissez au moins un projet."},
    )

    voeu2 = forms.ModelChoiceField(
        queryset=ProjetStage.objects.none(),
        label="Vœu 2",
        required=False,
        empty_label="Aucun"
    )

    voeu3 = forms.ModelChoiceField(
        queryset=ProjetStage.objects.none(),
        label="Vœu 3",
        required=False,
        empty_label="Aucun"
    )

    # Piège à robots : champ invisible que seul un programme remplit
    site_web = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "tabindex": "-1",
            "autocomplete": "off"
        })
    )

    def __init__(self, *args, session, **kwargs):
        super().__init__(*args, **kwargs)
        self.session = session

        projets = ProjetStage.objects.filter(
    session=session
).order_by("titre")

        for nom in ("voeu1", "voeu2", "voeu3"):
            self.fields[nom].queryset = projets

        for nom, champ in self.fields.items():
            if nom == "cv":
                champ.widget.attrs["class"] = FICHIER
            elif nom != "site_web":
                champ.widget.attrs["class"] = CHAMP

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        # RG4 : une seule demande par session
        if DemandeStage.objects.filter(
            session=self.session,
            email__iexact=email
        ).exists():
            raise forms.ValidationError(
                "Une demande a déjà été déposée avec cette adresse e-mail pour cette session."
            )

        return email

    def clean(self):
        donnees = super().clean()

        if donnees.get("site_web"):
            raise forms.ValidationError("Soumission refusée.")

        v1 = donnees.get("voeu1")
        v2 = donnees.get("voeu2")
        v3 = donnees.get("voeu3")

        if v3 and not v2:
            self.add_error(
                "voeu3",
                "Renseignez le vœu 2 avant le vœu 3."
            )

        choisis = [v for v in (v1, v2, v3) if v]

        # RG6 : chaque vœu concerne un projet différent
        if len(choisis) != len({v.pk for v in choisis}):
            raise forms.ValidationError(
                "Un même projet ne peut pas être choisi deux fois."
            )

        return donnees


class SessionForm(forms.ModelForm):
    class Meta:
        model = SessionStage
        fields = ["nom_session", "date_debut", "date_fin"]

        labels = {
            "nom_session": "Nom de la session",
            "date_debut": "Date de début",
            "date_fin": "Date de fin"
        }

        widgets = {
            "nom_session": forms.TextInput(attrs={
                "class": CHAMP_PROJET,
                "placeholder": "Ex. : Session été 2027"
            }),

            "date_debut": forms.DateInput(format="%Y-%m-%d", attrs={
                "type": "date",
                "class": CHAMP_PROJET
            }),

            "date_fin": forms.DateInput(format="%Y-%m-%d", attrs={
                "type": "date",
                "class": CHAMP_PROJET
            }),
        }

    def clean(self):
        donnees = super().clean()

        debut = donnees.get("date_debut")
        fin = donnees.get("date_fin")

        if debut and fin and fin < debut:
            self.add_error(
                "date_fin",
                "La date de fin doit être postérieure à la date de début."
            )

        return donnees


class ProfilEncadrantForm(forms.ModelForm):
    class Meta:
        model = Encadrant
        fields = ["experience", "competences", "capacite_accueil"]

        labels = {
            "experience": "Expérience professionnelle",
            "competences": "Compétences",
            "capacite_accueil": "Capacité totale d'accueil",
        }

        widgets = {
            "experience": forms.Textarea(attrs={
                "rows": 4,
                "class": CHAMP_PROJET,
                "placeholder": "Décrivez votre expérience professionnelle...",
            }),

            "competences": forms.Textarea(attrs={
                "rows": 4,
                "class": CHAMP_PROJET,
                "placeholder": "Vos compétences professionnelles...",
            }),

            "capacite_accueil": forms.NumberInput(attrs={
                "class": CHAMP_PROJET,
                "min": 0,
            }),
        }


class ProjetForm(forms.ModelForm):
    class Meta:
        model = ProjetStage

        fields = [
            "session",
            "titre",
            "description",
            "objectifs",
            "competences_requises",
            "capacite_accueil",
        ]

        labels = {
            "session": "Session de stage",
            "titre": "Titre du projet",
            "description": "Description",
            "objectifs": "Objectifs du projet",
            "competences_requises": "Compétences requises",
            "capacite_accueil": "Nombre de stagiaires à accueillir",
        }

        widgets = {
            "session": forms.Select(attrs={
                "class": CHAMP_PROJET,
            }),

            "titre": forms.TextInput(attrs={
                "class": CHAMP_PROJET,
                "placeholder": "Ex. : Développement d'une application web",
            }),

            "description": forms.Textarea(attrs={
                "class": CHAMP_PROJET + " min-h-[160px] resize-y",
                "rows": 5,
                "placeholder": "Présentez le contexte, le fonctionnement et le contenu de votre projet...",
            }),

            "objectifs": forms.Textarea(attrs={
                "class": CHAMP_PROJET + " min-h-[130px] resize-y",
                "rows": 4,
                "placeholder": "Décrivez les résultats attendus et les objectifs à atteindre...",
            }),

            "competences_requises": forms.Textarea(attrs={
                "class": CHAMP_PROJET + " min-h-[130px] resize-y",
                "rows": 4,
                "placeholder": "Ex. : Python, Django, HTML, CSS, JavaScript...",
            }),

            "capacite_accueil": forms.NumberInput(attrs={
                "class": CHAMP_PROJET,
                "min": 1,
                "placeholder": "Ex. : 2",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        sessions = SessionStage.objects.exclude(
            statut=SessionStage.Statut.CLOTUREE
        ).order_by("-date_debut")

        self.fields["session"].queryset = sessions

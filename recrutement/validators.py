
from django.core.exceptions import ValidationError

TAILLE_MAX = 5 * 1024 * 1024  # 5 Mo


def valider_cv(fichier):
    """Vérifie que le CV est un vrai fichier PDF de 5 Mo maximum."""

    if getattr(fichier, "_committed", False):
        return

    if not fichier.name.lower().endswith(".pdf"):
        raise ValidationError(
            "Le CV doit être au format PDF.",
            code="format",
        )

    if fichier.size > TAILLE_MAX:
        raise ValidationError(
            "Le CV dépasse la taille maximale autorisée (5 Mo).",
            code="taille",
        )

    debut = fichier.read(5)
    fichier.seek(0)

    if debut != b"%PDF-":
        raise ValidationError(
            "Le fichier envoyé n'est pas un véritable document PDF.",
            code="contenu",
        )

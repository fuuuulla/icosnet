import hashlib
import math
import time

from django.core.cache import cache

MAX_ECHECS = 3          # échecs consécutifs avant blocage
DUREE_BLOCAGE = 30      # secondes
VALIDITE_COMPTEUR = 900 # le compteur d'échecs s'efface après 15 minutes d'inactivité


# fnct utilise pour proteger la securite des emails dans cache 
def _cle(email, suffixe):
    empreinte = hashlib.sha256(email.strip().lower().encode()).hexdigest()
    return f"connexion:{suffixe}:{empreinte}"


def secondes_restantes(email):
    """Nombre de secondes de blocage restantes (0 si l'accès n'est pas bloqué)."""
    fin = cache.get(_cle(email, "fin"))
    if not fin:
        return 0
    return max(0, math.ceil(fin - time.time()))


def enregistrer_echec(email):
    cle = _cle(email, "echecs")
    echecs = cache.get(cle, 0) + 1
    if echecs >= MAX_ECHECS:
        cache.set(_cle(email, "fin"), time.time() + DUREE_BLOCAGE, timeout=DUREE_BLOCAGE)
        cache.delete(cle)
    else:
        cache.set(cle, echecs, timeout=VALIDITE_COMPTEUR)


def reinitialiser(email):
    """Appelé après une connexion réussie : les échecs consécutifs repartent de zéro."""
    cache.delete(_cle(email, "echecs"))
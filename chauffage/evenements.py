"""Sélection des événements actifs à une date donnée."""
from datetime import datetime


def en_dictionnaire(valeur):
    if isinstance(valeur, dict):
        return valeur
    if isinstance(valeur, list):
        return {str(i): item for i, item in enumerate(valeur) if isinstance(item, dict)}
    return {}


def actif(evenement, maintenant, mode):
    if not isinstance(evenement, dict):
        return False
    try:
        debut = datetime.strptime(evenement["debut"], "%H:%M").time()
        fin = datetime.strptime(evenement["fin"], "%H:%M").time()
    except (KeyError, ValueError, TypeError):
        return False
    # Les plages traversant minuit ne sont pas prises en charge.
    if not (debut <= maintenant.time() < fin):
        return False
    if mode == "travail":
        jours = evenement.get("jour")
        if not isinstance(jours, list) or len(jours) != 7:
            return False
        return jours[maintenant.weekday()] in (1, True, "1")
    return True


def consignes_actives(utilisateurs, maintenant):
    """Retourne la température maximale par identifiant de pièce."""
    resultat = {}
    for personne in utilisateurs.values():
        if not isinstance(personne, dict):
            continue
        mode = personne.get("etat")
        if mode not in ("present", "travail"):
            continue
        evenements = en_dictionnaire(personne.get("evenements"))
        for evenement in en_dictionnaire(evenements.get(mode)).values():
            if not actif(evenement, maintenant, mode):
                continue
            pieces = evenement.get("pieces", {})
            if not isinstance(pieces, dict):
                continue
            for identifiant, valeur in pieces.items():
                try:
                    temperature = float(valeur)
                except (TypeError, ValueError):
                    continue
                if not 5 <= temperature <= 30:
                    continue
                identifiant = str(identifiant)
                resultat[identifiant] = max(resultat.get(identifiant, temperature), temperature)
    return resultat

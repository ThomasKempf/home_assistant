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
    """
    Retourne un dictionnaire contenant la température maximale
    demandée pour chaque pièce, parmi les événements actuellement actifs.

    Seuls les utilisateurs en mode 'present' ou 'travail' sont pris en compte.
    Les températures doivent être comprises entre 5 et 30 °C.
    """
    # Dictionnaire qui contiendra la température maximale par pièce
    resultat = {}

    # Parcourt tous les utilisateurs
    for personne in utilisateurs.values():

        # Ignore les utilisateurs dont les données ne sont pas un dictionnaire
        if not isinstance(personne, dict):
            continue

        # Récupère l'état actuel de l'utilisateur
        mode = personne.get("etat")

        # Ne conserve que les modes 'present' et 'travail'
        if mode not in ("present", "travail"):
            continue

        # Récupère les événements de l'utilisateur sous forme de dictionnaire
        evenements = en_dictionnaire(personne.get("evenements"))

        # Parcourt les événements correspondant au mode actuel
        for evenement in en_dictionnaire(evenements.get(mode)).values():

            # Ignore les événements qui ne sont pas actifs actuellement
            if not actif(evenement, maintenant, mode):
                continue

            # Récupère les températures configurées pour chaque pièce
            pieces = evenement.get("pieces", {})

            # Vérifie que les données des pièces sont bien un dictionnaire
            if not isinstance(pieces, dict):
                continue

            # Parcourt chaque pièce et sa température configurée
            for identifiant, valeur in pieces.items():

                # Convertit la température en nombre décimal
                # Ignore les valeurs qui ne peuvent pas être converties
                try:
                    temperature = float(valeur)
                except (TypeError, ValueError):
                    continue

                # Ignore les températures hors de la plage autorisée (5 à 30 °C)
                if not 5 <= temperature <= 30:
                    continue

                # Convertit l'identifiant de la pièce en chaîne de caractères
                identifiant = str(identifiant)

                # Conserve la température la plus élevée pour cette pièce
                # Si la pièce n'existe pas encore, utilise la température actuelle
                resultat[identifiant] = max(
                    resultat.get(identifiant, temperature),
                    temperature
                )

    # Retourne le dictionnaire des températures maximales par pièce
    return resultat

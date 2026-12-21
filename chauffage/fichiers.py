
"""Lecture et écriture du fichier de configuration."""

from json_management import lire_json, ecrire_json


def charger(fichier='home_assistant.json'):
    """Charge et vérifie le contenu du fichier JSON."""

    donnees = lire_json(fichier)

    if (
        not isinstance(donnees, dict)
        or not isinstance(donnees.get("maison"), dict)
        or not isinstance(donnees.get("utilisateur"), dict)
    ):
        raise ValueError(
            "Le JSON doit contenir les objets 'maison' et 'utilisateur'."
        )

    return donnees

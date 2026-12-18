"""Fonction publique appelée depuis main.py."""
from datetime import datetime
from .fichiers import charger, sauvegarder
from .evenements import consignes_actives


def actualiser_consigne(fichier="home_assistant.json", maintenant=None):
    """Met à jour consigne_python pour chaque pièce et sauvegarde le JSON.

    Sans événement actif, la consigne minimale de la pièce est utilisée.
    'maintenant' permet de tester une date/heure précise.
    """
    if maintenant is None:
        maintenant = datetime.now()
    donnees = charger(fichier)
    actives = consignes_actives(donnees["utilisateur"], maintenant)
    resultat = {}
    for nom, piece in donnees["maison"].items():
        if not isinstance(piece, dict):
            continue
        identifiant = str(piece.get("id", ""))
        try:
            minimum = float(piece.get("consigne_mini", 7))
        except (TypeError, ValueError):
            minimum = 7.0
        consigne = max(minimum, actives.get(identifiant, minimum))
        piece["consigne_python"] = consigne
        resultat[nom] = consigne
    sauvegarder(fichier, donnees)
    return resultat

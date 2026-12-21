from datetime import datetime
from .fichiers import charger, sauvegarder
from .evenements import consignes_actives
from .chauffage import calculer_chauffe

def actualiser_consigne(fichier='home_assistant.json', maintenant=None):

    # Si aucune date n'est fournie, utiliser la date et l'heure actuelles
    if maintenant is None:
        maintenant = datetime.now()

    # Charger les données du fichier JSON
    donnees = charger(fichier)

    # Récupérer les consignes des programmes actuellement actifs
    # en fonction des utilisateurs et de l'heure actuelle
    actives = consignes_actives(donnees['utilisateur'], maintenant)
    print("active:",actives)

    # Dictionnaire qui contiendra les consignes calculées pour chaque pièce
    resultat = {}

    # Parcourir toutes les pièces de la maison
    for nom, piece in donnees['maison'].items():

        # Ignorer les éléments qui ne sont pas des dictionnaires
        if not isinstance(piece, dict):
            continue

        # Récupérer l'identifiant de la pièce sous forme de chaîne
        identifiant = str(piece.get('id', ''))

        # Récupérer la consigne minimale de la pièce
        # Si elle est absente ou invalide, utiliser 7 °C
        try:
            minimum = float(piece.get('consigne_mini', 7))
        except (TypeError, ValueError):
            minimum = 7.0

        # Récupérer la consigne du programme actif pour cette pièce
        # Si aucun programme n'est actif, utiliser la consigne minimale
        # Ne jamais descendre sous la consigne minimale
        consigne = max(minimum, actives.get(identifiant, minimum))
        print("consigne =", consigne, nom)
        # Enregistrer la consigne calculée dans les données de la pièce
        piece['consigne_python'] = consigne
    # Enregistrer les modifications dans le fichier JSON
    sauvegarder(fichier, donnees)

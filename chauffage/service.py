from datetime import datetime
from .fichiers import charger, sauvegarder
from .evenements import consignes_actives
from .chauffage import calculer_chauffe
import json
import os
from datetime import datetime

from pathlib import Path
import home_assistant_com as com  # Module contenant lire_tous_les_etats()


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

        if piece['manuel']:
            piece['consigne_python'] = piece['manuel_consigne']
            continue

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
    # actualiser l'état de chauffe
    calculer_chauffe(donnees['maison'])
    # Enregistrer les modifications dans le fichier JSON
    sauvegarder(fichier, donnees)




def actualise_temperature(fichier='home_assistant.json', afficher=True):
    """
    Actualise les températures de toutes les pièces
    avec une seule requête Home Assistant.
    """

    # Charger le fichier JSON
    chemin = Path(__file__).resolve().parent.parent / "home_assistant.json"

    with open(chemin, encoding='utf-8') as f:
        donnees = json.load(f)

    # Récupérer tous les états Home Assistant en une seule requête
    etats = com.lire_tous_les_etats()

    # Indexer les entités par identifiant
    entites = {
        etat['entity_id']: etat
        for etat in etats
        if isinstance(etat, dict) and 'entity_id' in etat
    }

    # Parcourir toutes les pièces
    for nom_piece, informations in donnees['maison'].items():

        if not isinstance(informations, dict):
            continue

        try:
            # Construire l'identifiant du thermostat
            # à partir de l'identifiant de la pièce
            identifiant = informations.get('id')

            if not identifiant:
                raise ValueError("Identifiant de pièce absent")

            entity_id = f"climate.{identifiant}_{identifiant}"

            # Rechercher le thermostat dans les états
            thermostat = entites.get(entity_id)

            if thermostat is None:
                raise ValueError(
                    f"Thermostat introuvable : {entity_id}"
                )

            # Lire la température actuelle
            temperature = thermostat.get(
                'attributes', {}
            ).get('current_temperature')

            if temperature is None:
                raise ValueError(
                    "Température indisponible"
                )

            temperature = float(temperature)

            # Récupérer la date de mise à jour de l'entité
            date_ha = thermostat.get('last_updated')

            if date_ha:
                date_mesure = datetime.fromisoformat(
                    date_ha.replace('Z', '+00:00')
                ).astimezone().strftime('%H:%M')
            else:
                date_mesure = None

            # Actualiser les données
            informations['temperature_actuel'] = temperature
            informations['date_mesure'] = date_mesure

            if afficher:
                print(
                    f"{nom_piece:<25} : "
                    f"{temperature:.1f} °C à {date_mesure}"
                )

        except Exception as erreur:
            if afficher:
                print(
                    f"{nom_piece:<25} : erreur - {erreur}"
                )

    # Sauvegarde atomique
    temporaire = chemin.with_suffix(chemin.suffix + '.tmp')

    try:
        with open(temporaire, 'w', encoding='utf-8') as f:
            json.dump(
                donnees,
                f,
                indent=4,
                ensure_ascii=False
            )

        os.replace(temporaire, chemin)

    finally:
        if temporaire.exists():
            temporaire.unlink()

    return donnees



def actualise_mode_manuel(fichier='home_assistant.json') -> bool:

    # Récupérer la date et l'heure actuelles
    maintenant = datetime.now()

    # Charger le fichier JSON
    donnees = charger(fichier)

    modification = False

    # Parcourir toutes les pièces
    for nom, piece in donnees['maison'].items():

        if not isinstance(piece, dict):
            continue

        # Ignorer les pièces sans mode manuel actif
        if not piece.get('manuel', False):
            continue

        # Récupérer la date de fin
        date_fin = piece.get('manuel_fin')

        if not date_fin:
            continue

        # Convertir la date JSON en datetime
        fin = datetime.fromisoformat(date_fin)

        # Vérifier si le mode manuel est terminé
        if maintenant >= fin:

            piece['manuel'] = False
            modification = True

            print(f"{nom} : mode manuel terminé")

    # Enregistrer les modifications
    sauvegarder(fichier, donnees)
    return modification
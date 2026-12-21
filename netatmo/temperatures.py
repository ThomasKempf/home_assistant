
from datetime import datetime

from . import config
from .pieces import temperature_piece

from json_management import lire_json, modifier_json


def lire_temperature(nom_piece, historique=1):

    if not isinstance(historique, int) or historique < 1:
        raise ValueError('historique doit être supérieur à 0')

    nom_netatmo = config.CORRESPONDANCE_PIECES.get(nom_piece)

    if not nom_netatmo:
        raise ValueError(
            f'Aucune correspondance Netatmo pour la pièce HA : {nom_piece}'
        )

    mesures = temperature_piece(
        nom_netatmo,
        heures=2
    )['mesures'][-historique:]

    print()
    print("mesure:", mesures)

    return list(reversed(mesures))


# Fonction pas efficace, n'actualise pas assez à l'heure
def _actualise_temperature(fichier='home_assistant.json', afficher=True):
    """
    Actualise les températures des différentes pièces de la maison
    à partir des dernières mesures disponibles.

    Les données sont lues depuis le gestionnaire JSON,
    mises à jour et sauvegardées de manière sécurisée.

    Args:
        fichier (str): Nom du fichier JSON à actualiser.
        afficher (bool): Affiche les températures actualisées
                         et les éventuelles erreurs si True.

    Returns:
        dict: Ensemble des données JSON après actualisation.
    """

    # Récupérer les données pour connaître les pièces
    donnees = lire_json()

    # Récupérer les mesures Netatmo en dehors du verrou JSON
    mesures_pieces = {}

    for nom_piece in donnees['maison']:

        try:
            mesures = lire_temperature(nom_piece, historique=1)

            print(nom_piece, mesures)

            if mesures:

                temperature = mesures[0]['temperature']

                date_mesure = datetime.fromtimestamp(
                    mesures[0]['timestamp']
                ).strftime('%H:%M')

                mesures_pieces[nom_piece] = {
                    'temperature_actuel': temperature,
                    'date_mesure': date_mesure
                }

                if afficher:
                    print(
                        f'{nom_piece:<25} : '
                        f'{temperature:.1f} °C à {date_mesure}'
                    )

            elif afficher:
                print(
                    f'{nom_piece:<25} : aucune mesure disponible'
                )

        except Exception as e:

            if afficher:
                print(f'{nom_piece:<25} : erreur - {e}')

    # Modifier et sauvegarder le JSON de manière sécurisée
    def modification(donnees):

        for nom_piece, mesures in mesures_pieces.items():

            informations = donnees['maison'].get(nom_piece)

            if not isinstance(informations, dict):
                continue

            informations['temperature_actuel'] = mesures['temperature_actuel']
            informations['date_mesure'] = mesures['date_mesure']

    donnees = modifier_json(modification)

    return donnees

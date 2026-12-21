import json
import os
from datetime import datetime
from . import config
from .pieces import temperature_piece

def lire_temperature(nom_piece, historique=1):
    if not isinstance(historique, int) or historique < 1:
        raise ValueError('historique doit être supérieur à 0')
    nom_netatmo = config.CORRESPONDANCE_PIECES.get(nom_piece)
    if not nom_netatmo:
        raise ValueError(f'Aucune correspondance Netatmo pour la pièce HA : {nom_piece}')
    mesures = temperature_piece(nom_netatmo, heures=2)['mesures'][-historique:]
    print()
    print("mesure:",mesures)
    return list(reversed(mesures))

# fonction pas efficace, n'actualiser pas assez à l'heure
def _actualise_temperature(fichier='home_assistant.json', afficher=True):
    """
    Actualise les températures des différentes pièces de la maison
    à partir des dernières mesures disponibles.

    Les données sont lues depuis un fichier JSON, mises à jour,
    puis sauvegardées de manière sécurisée.

    Args:
        fichier (str): Nom du fichier JSON à actualiser.
                       Par défaut : 'home_assistant.json'.
        afficher (bool): Affiche les températures actualisées
                         et les éventuelles erreurs si True.

    Returns:
        dict: Ensemble des données JSON après actualisation.
    """

    # Récupère le chemin complet du fichier de configuration.
    chemin = config.chemin_json(fichier)

    # Charge les données existantes du fichier JSON.
    with open(chemin, encoding='utf-8') as f:
        donnees = json.load(f)

    # Parcourt toutes les pièces définies dans la section 'maison'.
    for nom_piece, informations in donnees['maison'].items():
        try:
            # Récupère la dernière mesure de température de la pièce.
            mesures = lire_temperature(nom_piece, historique=1)
            print(nom_piece, mesures)

            # Vérifie qu'une mesure est disponible.
            if mesures:
                # Extrait la température de la dernière mesure.
                temperature = mesures[0]['temperature']

                # Convertit le timestamp Unix en heure locale (HH:MM).
                date_mesure = datetime.fromtimestamp(
                    mesures[0]['timestamp']
                ).strftime('%H:%M')

                # Met à jour les informations de la pièce.
                informations['temperature_actuel'] = temperature
                informations['date_mesure'] = date_mesure

                # Affiche la température si l'option est activée.
                if afficher:
                    print(
                        f'{nom_piece:<25} : '
                        f'{temperature:.1f} °C à {date_mesure}'
                    )

            # Signale l'absence de mesure si l'affichage est activé.
            elif afficher:
                print(f'{nom_piece:<25} : aucune mesure disponible')

        # Capture les erreurs éventuelles pour ne pas interrompre
        # l'actualisation des autres pièces.
        except Exception as e:
            print(f'{nom_piece:<25} : erreur - {e}')

    # Prépare un fichier temporaire pour sécuriser la sauvegarde.
    # Il est créé dans le même répertoire que le fichier original.
    temporaire = chemin.with_suffix(chemin.suffix + '.tmp')

    try:
        # Écrit les données actualisées dans le fichier temporaire.
        with open(temporaire, 'w', encoding='utf-8') as f:
            json.dump(
                donnees,
                f,
                indent=4,
                ensure_ascii=False
            )

        # Remplace le fichier original par le fichier temporaire.
        # Cette opération est atomique sur un même système de fichiers.
        os.replace(temporaire, chemin)

    finally:
        # Supprime le fichier temporaire s'il existe encore.
        # Cela évite de laisser des fichiers inutiles après une erreur.
        if temporaire.exists():
            temporaire.unlink()

    # Retourne les données actualisées en mémoire.
    return donnees


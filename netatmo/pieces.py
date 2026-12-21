import time
from datetime import datetime
from .api import api
from . import config

def liste_pieces(actualiser=False):
    """Liste mise en cache; homesdata seulement au premier appel ou si actualiser=True."""
    if config.PIECES_NETATMO and not actualiser:
        return list(config.PIECES_NETATMO)
    resultat = []
    for maison in api('homesdata').get('homes', []):
        for piece in maison.get('rooms', []):
            resultat.append({'maison': maison.get('name'), 'home_id': maison.get('id'), 'piece': piece.get('name'), 'room_id': piece.get('id'), 'module_ids': piece.get('module_ids', [])})
    config.PIECES_NETATMO[:] = resultat
    return list(resultat)




def temperature_piece(nom_piece, heures=3):
    """
    Récupère l'historique des températures d'une pièce Netatmo
    sur une période définie en heures.

    Affiche également des informations de contrôle permettant
    de vérifier la période demandée à l'API et la fraîcheur
    de la dernière mesure reçue.

    Args:
        nom_piece (str): Nom de la pièce Netatmo recherchée.
        heures (int): Durée de l'historique à récupérer en heures.
                      Par défaut : 3 heures.

    Returns:
        dict: Dictionnaire contenant :
            - piece : nom de la pièce ;
            - mesures : liste des mesures chronologiques,
                        de la plus ancienne à la plus récente.

    Raises:
        ValueError: Si la pièce demandée est introuvable.
    """

    # Recherche la pièce dans la liste des pièces Netatmo.
    # casefold() permet une comparaison sans tenir compte
    # des majuscules et minuscules.
    piece = next(
        (
            p for p in liste_pieces()
            if p['piece'].casefold() == nom_piece.casefold()
        ),
        None
    )

    # Vérifie que la pièce existe dans Netatmo.
    # Interrompt la fonction si aucune correspondance n'est trouvée.
    if piece is None:
        raise ValueError(f'Pièce Netatmo introuvable : {nom_piece}')

    # Récupère la date et l'heure actuelles sous forme de timestamp Unix.
    maintenant = int(time.time())

    # Prépare les paramètres de la requête envoyée à l'API Netatmo.
    params = {
        'home_id': piece['home_id'],        # Identifiant du logement.
        'room_id': piece['room_id'],        # Identifiant de la pièce.
        'scale': '30min',                   # Granularité des mesures.
        'type': 'temperature',              # Type de mesure demandé.
        'date_begin': maintenant - heures * 3600,  # Début de la période.
        'date_end': maintenant,             # Fin de la période.
        'limit': 1024,                      # Nombre maximal de mesures.
        'optimize': False,                  # Désactive l'optimisation.
        'real_time': True                   # Demande les données récentes.
    }

    # Affiche les paramètres temporels de la requête
    # pour vérifier que la bonne période est demandée.
    print(f'\n--- Requête température : {nom_piece} ---')
    print(f"Début demandé : {datetime.fromtimestamp(params['date_begin'])}")
    print(f"Fin demandée  : {datetime.fromtimestamp(params['date_end'])}")
    print(f"Durée demandée : {heures} heures")
    print(f"Mode temps réel : {params['real_time']}")

    # Initialise la liste destinée à recevoir les mesures.
    mesures = []

    # Interroge l'API Netatmo pour récupérer l'historique
    # des températures de la pièce sur la période demandée.
    #
    # L'API retourne un dictionnaire contenant :
    # - une clé correspondant au timestamp de la mesure ;
    # - une valeur contenant les données mesurées.
    reponse = api('getroommeasure', params)

    print("Type de réponse :", type(reponse))
    print("Réponse Netatmo :", reponse)

    for timestamp, valeurs in reponse.items():
        try:
            # Convertit la température reçue en nombre décimal.
            temperature = float(valeurs[0])

            # Convertit le timestamp en entier.
            timestamp = int(timestamp)

            # Ajoute la mesure à la liste avec trois informations :
            # - heure : date lisible au format jour/mois/année heure:minute ;
            # - timestamp : date Unix pour permettre le tri chronologique ;
            # - temperature : température mesurée en degrés Celsius.
            mesures.append({
                'heure': datetime.fromtimestamp(timestamp).strftime(
                    '%d/%m/%Y %H:%M'
                ),
                'timestamp': timestamp,
                'temperature': temperature
            })

        # Ignore les mesures dont les données sont absentes,
        # incorrectes ou impossibles à convertir.
        except (ValueError, TypeError, IndexError, KeyError):
            continue

    # Trie les mesures par timestamp croissant.
    # La première mesure est la plus ancienne.
    # La dernière mesure est la plus récente.
    mesures.sort(key=lambda x: x['timestamp'])

    # Affiche les informations permettant de contrôler
    # les données réellement retournées par l'API.
    print(f'Nombre de mesures reçues : {len(mesures)}')

    if mesures:
        # Affiche la première mesure de l'historique.
        print(
            f"Première mesure : {mesures[0]['heure']} "
            f"({mesures[0]['temperature']} °C)"
        )

        # Affiche la dernière mesure de l'historique.
        print(
            f"Dernière mesure : {mesures[-1]['heure']} "
            f"({mesures[-1]['temperature']} °C)"
        )

        # Calcule le retard de la dernière mesure par rapport
        # à l'heure actuelle, exprimé en minutes.
        retard = maintenant - mesures[-1]['timestamp']

        # Affiche l'âge de la dernière mesure.
        # Permet de détecter des données anciennes ou non actualisées.
        print(f'Âge de la dernière mesure : {retard / 60:.1f} minutes')

    else:
        # Signale qu'aucune mesure exploitable n'a été reçue.
        print('Aucune mesure retournée par Netatmo.')

    # Séparateur visuel pour faciliter la lecture des résultats.
    print('------------------------------------------\n')

    # Retourne le nom de la pièce et la liste des mesures.
    # Les mesures sont classées de la plus ancienne à la plus récente.
    return {
        'piece': nom_piece,
        'mesures': mesures
    }

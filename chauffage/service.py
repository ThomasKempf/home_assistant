
from datetime import datetime

from .evenements import consignes_actives
from .chauffage import calculer_chauffe

from json_management import lire_json, modifier_json

import home_assistant_com as com


def actualiser_consigne(fichier='home_assistant.json', maintenant=None):
    """
    Actualise les consignes de chauffage de toutes les pièces.
    """

    if maintenant is None:
        maintenant = datetime.now()

    def modification(donnees):

        # Récupérer les consignes des programmes actifs
        actives = consignes_actives(
            donnees['utilisateur'],
            maintenant
        )

        print("active:", actives)

        # Parcourir toutes les pièces
        for nom, piece in donnees['maison'].items():

            if not isinstance(piece, dict):
                continue

            # Gestion du mode manuel
            if piece.get('manuel', False):
                piece['consigne_python'] = piece['manuel_consigne']
                continue

            # Identifiant de la pièce
            identifiant = str(piece.get('id', ''))

            # Consigne minimale
            try:
                minimum = float(piece.get('consigne_mini', 7))
            except (TypeError, ValueError):
                minimum = 7.0

            # Calcul de la consigne
            consigne = max(
                minimum,
                actives.get(identifiant, minimum)
            )

            print("consigne =", consigne, nom)

            piece['consigne_python'] = consigne

        # Actualiser l'état de chauffe
        calculer_chauffe(donnees['maison'])

    # Lecture, modification et sauvegarde sécurisées
    modifier_json(modification)


def actualise_temperature(fichier='home_assistant.json', afficher=True):
    """
    Actualise les températures de toutes les pièces
    avec une seule requête Home Assistant.
    """

    # Récupérer tous les états Home Assistant
    etats = com.lire_tous_les_etats()

    # Indexer les entités par identifiant
    entites = {
        etat['entity_id']: etat
        for etat in etats
        if isinstance(etat, dict) and 'entity_id' in etat
    }

    def modification(donnees):

        # Parcourir toutes les pièces
        for nom_piece, informations in donnees['maison'].items():

            if not isinstance(informations, dict):
                continue

            try:
                # Identifiant de la pièce
                identifiant = informations.get('id')

                if not identifiant:
                    raise ValueError("Identifiant de pièce absent")

                # Identifiant du thermostat
                entity_id = f"climate.{identifiant}_{identifiant}"

                # Rechercher le thermostat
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
                    raise ValueError("Température indisponible")

                temperature = float(temperature)

                # Date de mise à jour Home Assistant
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

    # Modification et sauvegarde sécurisées
    return modifier_json(modification)


def actualise_mode_manuel(fichier='home_assistant.json') -> bool:
    """
    Vérifie si les modes manuels sont terminés.
    Désactive automatiquement les modes expirés.
    """

    maintenant = datetime.now()

    modification_effectuee = False

    def modification(donnees):

        nonlocal modification_effectuee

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

            # Convertir la date
            fin = datetime.fromisoformat(date_fin)

            # Vérifier si le mode manuel est terminé
            if maintenant >= fin:

                piece['manuel'] = False

                modification_effectuee = True

                print(f"{nom} : mode manuel terminé")

    # Modification et sauvegarde sécurisées
    modifier_json(modification)

    return modification_effectuee

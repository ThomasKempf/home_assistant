"""Pilotage HA sans commandes inutiles; identification automatique par zone."""
from .home_assistant import connexion_home_assistant, commande_ha


def _trouver_climate(ws, nom_piece):
    """
    Recherche l'entité climate associée à une pièce Home Assistant.

    La fonction récupère les zones, appareils et entités via WebSocket,
    puis identifie le thermostat appartenant à la pièce demandée.

    Elle retourne l'entity_id du thermostat (ex. : climate.salon_salon).

    Une erreur est levée si :
    - La pièce n'existe pas dans Home Assistant.
    - Aucun thermostat n'est trouvé dans cette pièce.
    - Plusieurs thermostats sont associés à cette pièce.
    """
    zones = commande_ha(ws, 1, {'type': 'config/area_registry/list'})
    appareils = commande_ha(ws, 2, {'type': 'config/device_registry/list'})
    entites = commande_ha(ws, 3, {'type': 'config/entity_registry/list'})
    zone = next((z for z in zones if str(z.get('name', '')).casefold() == nom_piece.casefold()), None)
    if zone is None:
        raise ValueError(f'Pièce Home Assistant introuvable : {nom_piece}')
    area_id = zone['area_id']
    appareils_zone = {a['id'] for a in appareils if a.get('area_id') == area_id}
    climats = sorted({e['entity_id'] for e in entites
                      if e.get('entity_id', '').startswith('climate.')
                      and (e.get('area_id') == area_id or e.get('device_id') in appareils_zone)})
    if len(climats) != 1:
        raise ValueError(f'{len(climats)} thermostats trouvés dans {nom_piece} : {climats}')
    return climats[0]


def trouver_climate(nom_piece):
    ws = connexion_home_assistant()
    try:
        return _trouver_climate(ws, nom_piece)
    finally:
        ws.close()


def _etat_climate(ws, entity_id):
    """
    Récupère l'état actuel d'un thermostat Home Assistant.

    Paramètres :
        ws : connexion WebSocket déjà ouverte avec Home Assistant.
        entity_id : identifiant du thermostat (ex. : climate.salon_salon).

    Fonctionnement :
        1. Récupère les états de toutes les entités Home Assistant.
        2. Recherche le thermostat correspondant à entity_id.
        3. Retourne ses informations complètes.

    Retour :
        Dictionnaire contenant l'état et les attributs du thermostat.

    Erreur :
        ValueError si le thermostat est introuvable.
    """

    # Récupérer les états de toutes les entités Home Assistant
    # Une seule requête get_states renvoie l'ensemble des entités
    etats = commande_ha(ws, 4, {'type': 'get_states'})

    # Rechercher l'entité correspondant à l'identifiant demandé
    etat = next(
        (e for e in etats if e.get('entity_id') == entity_id),
        None
    )

    # Si aucune entité ne correspond, signaler une erreur
    if etat is None:
        raise ValueError(
            f'Entité climate introuvable : {entity_id}'
        )

    # Retourner l'état complet du thermostat
    # Contient notamment state, attributes et entity_id
    return etat


def initialiser_correspondance_climate():
    """
    Recherche les thermostats de toutes les pièces Home Assistant
    et mémorise leurs entity_id pour les réutiliser ensuite.
    """

    global CORRESPONDANCE_CLIMATE

    ws = connexion_home_assistant()

    try:
        zones = commande_ha(
            ws, 1, {'type': 'config/area_registry/list'}
        )

        appareils = commande_ha(
            ws, 2, {'type': 'config/device_registry/list'}
        )

        entites = commande_ha(
            ws, 3, {'type': 'config/entity_registry/list'}
        )

        correspondances = {}

        for zone in zones:

            nom_piece = zone['name']
            area_id = zone['area_id']

            appareils_zone = {
                a['id']
                for a in appareils
                if a.get('area_id') == area_id
            }

            climats = sorted({
                e['entity_id']
                for e in entites
                if e.get('entity_id', '').startswith('climate.')
                and (
                    e.get('area_id') == area_id
                    or e.get('device_id') in appareils_zone
                )
            })

            if len(climats) == 1:
                correspondances[nom_piece] = climats[0]

        CORRESPONDANCE_CLIMATE = correspondances

    finally:
        ws.close()


def verifier_consigne(nom_piece, consigne, afficher:bool=False):
    ws = connexion_home_assistant()
    try:
        entity_id = _trouver_climate(ws, nom_piece)
        etat = _etat_climate(ws, entity_id)
        valeur = etat.get('attributes', {}).get('temperature')
        if valeur is None:
            raise ValueError(f'Consigne indisponible pour {nom_piece}')
        resultat = abs(float(valeur) - float(consigne)) < 0.01
        if afficher: print(f'{nom_piece} : consigne demandée = {consigne} °C, consigne Home Assistant = {valeur} °C')
        return resultat
    finally:
        ws.close()


def chauffe_piece(nom_piece, consigne, afficher: bool = True):
    """
    Applique une consigne de chauffage à une pièce via Home Assistant.

    Fonctionnement :
    1. Vérifie que la consigne est comprise entre 5 et 30 °C.
    2. Ouvre une connexion WebSocket avec Home Assistant.
    3. Recherche le thermostat associé à la pièce.
    4. Récupère son mode de fonctionnement et sa consigne actuelle.
    5. Compare la consigne actuelle avec celle demandée.
    6. Active le mode chauffage si le thermostat est éteint.
    7. Envoie la nouvelle température uniquement si nécessaire.
    8. Ferme la connexion WebSocket.

    Paramètres :
        nom_piece : nom de la pièce dans Home Assistant.
        consigne : température souhaitée en °C.
        afficher : active les messages d'information si True.

    Retour :
        True  : au moins une commande a été envoyée.
        False : aucune modification nécessaire.

    Une erreur est levée si la consigne est invalide,
    si le thermostat est introuvable ou si son état est inexploitable.
    """

    # ==================================================
    # 1. VERIFICATION DE LA CONSIGNE
    # ==================================================

    # Refuser les booléens, les valeurs non numériques
    # et les températures en dehors de la plage 5 à 30 °C
    if isinstance(consigne, bool) or not isinstance(consigne, (int, float)) or not 5 <= consigne <= 30:
        raise ValueError('La consigne doit être un nombre entre 5 et 30 °C')

    # ==================================================
    # 2. CONNEXION A HOME ASSISTANT
    # ==================================================

    # Ouvrir une connexion WebSocket avec Home Assistant
    # Toutes les opérations suivantes utilisent cette même connexion
    ws = connexion_home_assistant()

    try:

        # ==================================================
        # 3. IDENTIFICATION DU THERMOSTAT
        # ==================================================

        # Rechercher l'entité climate associée au nom de la pièce
        # Exemple : "Salon" -> "climate.salon_salon"
        # Rechercher le thermostat sans tenir compte des majuscules/minuscules
        entity_id = next(
            (
                valeur
                for cle, valeur in CORRESPONDANCE_CLIMATE.items()
                if cle.casefold() == nom_piece.casefold()
            ),
            None
        )

        # Vérifier qu'une correspondance existe
        if entity_id is None:
            raise ValueError(
                f'Aucun thermostat trouvé pour la pièce : {nom_piece}'
            )

        # ==================================================
        # 4. LECTURE DE L'ETAT ACTUEL
        # ==================================================

        # Récupérer les informations du thermostat
        etat = _etat_climate(ws, entity_id)

        # Mode de fonctionnement actuel
        # Exemple : "off", "heat", "auto"
        mode = etat.get('state')

        # Liste des modes disponibles pour ce thermostat
        modes = etat.get('attributes', {}).get('hvac_modes', [])

        # Consigne actuellement enregistrée dans Home Assistant
        valeur = etat.get('attributes', {}).get('temperature')

        # Si Home Assistant ne fournit pas la consigne actuelle,
        # arrêter le traitement pour éviter une commande non maîtrisée
        if valeur is None:
            raise ValueError(
                f'Consigne actuelle indisponible pour {nom_piece}'
            )

        # ==================================================
        # 5. COMPARAISON DES CONSIGNES
        # ==================================================

        # Vérifier si la consigne demandée est différente
        # de la consigne actuelle d'au moins 0,01 °C
        changer_temperature = (
            abs(float(valeur) - float(consigne)) >= 0.01
        )

        # Vérifier si le thermostat est éteint
        # et si le mode "heat" est disponible
        #
        # Ne pas modifier le mode si le thermostat est déjà
        # en "heat" ou en "auto"
        changer_mode = mode == 'off' and 'heat' in modes

        # Si le thermostat est éteint mais ne possède pas
        # de mode "heat", impossible de l'activer
        if mode == 'off' and not changer_mode:
            raise ValueError(
                f'Impossible d’activer le chauffage pour {nom_piece} : '
                f'mode heat indisponible'
            )

        # ==================================================
        # 6. VERIFICATION DES MODIFICATIONS NECESSAIRES
        # ==================================================

        # Si le mode est déjà correct et que la consigne
        # est identique, ne transmettre aucune commande
        if not changer_mode and not changer_temperature:

            if afficher:
                print(
                    f'{nom_piece} : consigne déjà correcte, '
                    'aucune commande envoyée.'
                )

            return False


        '''
        test sans activer juste avec la consigne pour éviter des demandes inutiles

        # ==================================================
        # 7. ACTIVATION DU CHAUFFAGE SI NECESSAIRE
        # ==================================================

        # Si le thermostat est éteint, demander à Home Assistant
        # de passer en mode chauffage
        if changer_mode:

            commande_ha(
                ws,
                5,
                {
                    'type': 'call_service',
                    'domain': 'climate',
                    'service': 'set_hvac_mode',
                    'service_data': {
                        'entity_id': entity_id,
                        'hvac_mode': 'heat'
                    }
                }
            )
        '''
        # ==================================================
        # 8. ENVOI DE LA NOUVELLE CONSIGNE
        # ==================================================

        # Envoyer la température uniquement si elle diffère
        # de la consigne actuellement enregistrée
        if changer_temperature:

            commande_ha(
                ws,
                6,
                {
                    'type': 'call_service',
                    'domain': 'climate',
                    'service': 'set_temperature',
                    'service_data': {
                        'entity_id': entity_id,
                        'temperature': float(consigne)
                    }
                }
            )

        # ==================================================
        # 9. AFFICHAGE ET RESULTAT
        # ==================================================

        # Afficher la consigne demandée si afficher = True
        if afficher:
            print(
                f'{nom_piece} : consigne demandée '
                f'{consigne:.1f} °C à Home Assistant'
            )

        # Au moins une commande a été envoyée
        return True

    # ==================================================
    # 10. FERMETURE DE LA CONNEXION
    # ==================================================

    finally:

        # Fermer systématiquement la connexion WebSocket,
        # même si une erreur survient pendant le traitement
        ws.close()


def liste_climats():
    ws = connexion_home_assistant()
    try:
        etats = commande_ha(ws, 1, {'type': 'get_states'})
        for etat in etats:
            if etat.get('entity_id', '').startswith('climate.'):
                print({'entity_id': etat['entity_id'], 'nom': etat.get('attributes', {}).get('friendly_name')})
    finally:
        ws.close()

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


def chauffe_piece(
    nom_piece,
    consigne,
    ws,
    etats,
    commande_id,
    afficher: bool = True
):
    """
    Applique une consigne à un thermostat Home Assistant.

    Paramètres :
        nom_piece : nom de la pièce.
        consigne : température demandée.
        ws : connexion WebSocket déjà ouverte.
        etats : états Home Assistant déjà récupérés.
        commande_id : identifiant unique de la commande.
        afficher : active les messages.

    Retour :
        True : commande envoyée.
        False : aucune commande nécessaire.

    Cette fonction :
    - N'ouvre aucune connexion.
    - Ne ferme aucune connexion.
    - N'effectue aucune requête get_states.
    - Utilise les correspondances climate mémorisées.
    """

    # ==================================================
    # 1. VERIFICATION DE LA CONSIGNE
    # ==================================================

    if (
        isinstance(consigne, bool)
        or not isinstance(consigne, (int, float))
        or not 5 <= consigne <= 30
    ):
        raise ValueError(
            "La consigne doit être comprise entre 5 et 30 °C"
        )

    if afficher:
        print(f"\n========== {nom_piece} ==========")
        print(f"Consigne demandée : {consigne} °C")

    # ==================================================
    # 2. IDENTIFICATION DU THERMOSTAT
    # ==================================================

    entity_id = next(
        (
            valeur
            for cle, valeur in CORRESPONDANCE_CLIMATE.items()
            if cle.casefold() == nom_piece.casefold()
        ),
        None
    )

    if entity_id is None:
        raise ValueError(
            f"Aucun thermostat trouvé pour {nom_piece}"
        )

    if afficher:
        print(f"Thermostat : {entity_id}")

    # ==================================================
    # 3. RECUPERATION DE L'ETAT EN MEMOIRE
    # ==================================================

    # Rechercher le thermostat dans les états déjà récupérés.
    # Aucune nouvelle requête Home Assistant.
    etat = next(
        (
            e
            for e in etats
            if e.get("entity_id") == entity_id
        ),
        None
    )

    if etat is None:
        raise ValueError(
            f"État introuvable : {entity_id}"
        )

    # ==================================================
    # 4. LECTURE DE LA CONSIGNE ACTUELLE
    # ==================================================

    valeur = etat.get(
        "attributes",
        {}
    ).get("temperature")

    if valeur is None:
        raise ValueError(
            f"Consigne HA indisponible pour {nom_piece}"
        )

    if afficher:
        print(f"Consigne actuelle HA : {valeur} °C")

    # ==================================================
    # 5. COMPARAISON
    # ==================================================

    changer_temperature = (
        abs(float(valeur) - float(consigne)) >= 0.01
    )

    if not changer_temperature:

        if afficher:
            print(
                f"{nom_piece} : consigne déjà correcte, "
                "aucune commande envoyée."
            )

        return False

    # ==================================================
    # 6. ENVOI DE LA CONSIGNE
    # ==================================================

    if afficher:
        print(
            f"Envoi consigne {consigne} °C "
            f"(commande ID {commande_id})...",
            flush=True
        )

    commande_ha(
        ws,
        commande_id,
        {
            "type": "call_service",
            "domain": "climate",
            "service": "set_temperature",
            "service_data": {
                "entity_id": entity_id,
                "temperature": float(consigne)
            }
        }
    )

    if afficher:
        print(
            f"{nom_piece} : réponse HA reçue.",
            flush=True
        )

    return True


def liste_climats():
    ws = connexion_home_assistant()
    try:
        etats = commande_ha(ws, 1, {'type': 'get_states'})
        for etat in etats:
            if etat.get('entity_id', '').startswith('climate.'):
                print({'entity_id': etat['entity_id'], 'nom': etat.get('attributes', {}).get('friendly_name')})
    finally:
        ws.close()

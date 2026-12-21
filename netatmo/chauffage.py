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


def chauffe_piece(nom_piece, consigne, afficher: bool = True, ws=None, etats=None):
    """
    Applique une consigne de chauffage à une pièce via Home Assistant.

    Fonctionnement :
    1. Vérifie la consigne demandée.
    2. Utilise une connexion WebSocket existante ou en ouvre une.
    3. Recherche le thermostat dans les correspondances mémorisées.
    4. Récupère son état depuis les données déjà chargées.
    5. Compare les consignes.
    6. Envoie une nouvelle consigne uniquement si nécessaire.
    7. Ferme la connexion uniquement si elle a été ouverte ici.

    Paramètres :
        nom_piece : nom de la pièce Home Assistant.
        consigne : température souhaitée en °C.
        afficher : affiche les informations si True.
        ws : connexion WebSocket existante (facultatif).
        etats : liste des états Home Assistant (facultatif).

    Retour :
        True : une commande a été envoyée.
        False : aucune commande nécessaire.
    """

    # ==================================================
    # 1. VERIFICATION DE LA CONSIGNE
    # ==================================================

    if afficher:
        print(f"\n========== {nom_piece} ==========", flush=True)
        print(f"Consigne demandée : {consigne} °C", flush=True)
        print("1. Vérification de la consigne...", flush=True)

    # Refuser les booléens et les valeurs non numériques.
    # La température doit être comprise entre 5 et 30 °C.
    if (
        isinstance(consigne, bool)
        or not isinstance(consigne, (int, float))
        or not 5 <= consigne <= 30
    ):
        raise ValueError(
            "La consigne doit être un nombre entre 5 et 30 °C"
        )

    # ==================================================
    # 2. CONNEXION HOME ASSISTANT
    # ==================================================

    # Vérifier si une connexion a été fournie.
    connexion_locale = ws is None

    # Ouvrir une connexion uniquement si nécessaire.
    if connexion_locale:

        if afficher:
            print("2. Ouverture connexion WebSocket...", flush=True)

        ws = connexion_home_assistant()

        if afficher:
            print("   Connexion ouverte.", flush=True)

    else:

        if afficher:
            print("2. Réutilisation connexion WebSocket.", flush=True)

    try:

        # ==================================================
        # 3. IDENTIFICATION DU THERMOSTAT
        # ==================================================

        if afficher:
            print("3. Recherche du thermostat...", flush=True)

        # Rechercher le thermostat dans les correspondances
        # initialisées au démarrage du programme.
        # La comparaison ignore les majuscules/minuscules.
        entity_id = next(
            (
                valeur
                for cle, valeur in CORRESPONDANCE_CLIMATE.items()
                if cle.casefold() == nom_piece.casefold()
            ),
            None
        )

        # Vérifier qu'un thermostat a été trouvé.
        if entity_id is None:
            raise ValueError(
                f"Aucun thermostat trouvé pour la pièce : {nom_piece}"
            )

        if afficher:
            print(f"   Thermostat : {entity_id}", flush=True)

        # ==================================================
        # 4. RECUPERATION DE L'ETAT DU THERMOSTAT
        # ==================================================

        if afficher:
            print("4. Récupération de l'état climatique...", flush=True)

        # Si les états n'ont pas été fournis,
        # les récupérer depuis Home Assistant.
        if etats is None:

            if afficher:
                print("   Requête get_states...", flush=True)

            etat = _etat_climate(ws, entity_id)

        else:

            # Utiliser les états déjà récupérés.
            # Aucune nouvelle requête Home Assistant.
            if afficher:
                print("   Utilisation des états en mémoire.", flush=True)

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
                    f"Entité climate introuvable : {entity_id}"
                )

        if afficher:
            print("   État climatique récupéré.", flush=True)

        # ==================================================
        # 5. LECTURE DES INFORMATIONS
        # ==================================================

        # Récupérer le mode actuel du thermostat.
        mode = etat.get("state")

        # Récupérer les modes disponibles.
        modes = etat.get("attributes", {}).get("hvac_modes", [])

        # Récupérer la consigne actuellement enregistrée
        # dans Home Assistant.
        valeur = etat.get("attributes", {}).get("temperature")

        if afficher:
            print(f"5. Mode actuel : {mode}", flush=True)
            print(f"   Modes disponibles : {modes}", flush=True)
            print(f"   Consigne HA : {valeur} °C", flush=True)

        # Vérifier que la consigne est disponible.
        if valeur is None:
            raise ValueError(
                f"Consigne actuelle indisponible pour {nom_piece}"
            )

        # ==================================================
        # 6. COMPARAISON DES CONSIGNES
        # ==================================================

        # Comparer la consigne actuelle et la consigne demandée.
        # Une différence inférieure à 0,01 °C est ignorée.
        changer_temperature = (
            abs(float(valeur) - float(consigne)) >= 0.01
        )

        if afficher:
            print("6. Comparaison des consignes...", flush=True)
            print(f"   Consigne actuelle : {valeur} °C", flush=True)
            print(f"   Consigne demandée : {consigne} °C", flush=True)
            print(
                f"   Modification nécessaire : {changer_temperature}",
                flush=True
            )

        # ==================================================
        # 7. VERIFICATION DES MODIFICATIONS
        # ==================================================

        # Si la consigne est déjà correcte,
        # ne transmettre aucune commande.
        if not changer_temperature:

            if afficher:
                print(
                    f"{nom_piece} : consigne déjà correcte, "
                    "aucune commande envoyée.",
                    flush=True
                )

            return False

        # ==================================================
        # 8. ENVOI DE LA NOUVELLE CONSIGNE
        # ==================================================

        if afficher:
            print(
                f"8. Envoi de la consigne {consigne} °C...",
                flush=True
            )

        # Envoyer la nouvelle consigne à Home Assistant.
        # Home Assistant se charge ensuite de communiquer
        # avec Netatmo.
        commande_ha(
            ws,
            6,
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
                "   Réponse de Home Assistant reçue.",
                flush=True
            )

        # ==================================================
        # 9. RESULTAT
        # ==================================================

        if afficher:
            print(
                f"{nom_piece} : consigne {consigne:.1f} °C "
                "envoyée à Home Assistant.",
                flush=True
            )

            print(
                f"========== FIN {nom_piece} ==========\n",
                flush=True
            )

        return True

    # ==================================================
    # 10. FERMETURE DE LA CONNEXION
    # ==================================================

    finally:

        # Fermer uniquement les connexions ouvertes
        # directement par cette fonction.
        #
        # Si la connexion est partagée entre plusieurs pièces,
        # elle reste ouverte.
        if connexion_locale:

            if afficher:
                print("10. Fermeture connexion WebSocket...", flush=True)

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

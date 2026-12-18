"""Pilotage HA sans commandes inutiles; identification automatique par zone."""
from .home_assistant import connexion_home_assistant, commande_ha


def _trouver_climate(ws, nom_piece):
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
    etats = commande_ha(ws, 4, {'type': 'get_states'})
    etat = next((e for e in etats if e.get('entity_id') == entity_id), None)
    if etat is None:
        raise ValueError(f'Entité climate introuvable : {entity_id}')
    return etat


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


def chauffe_piece(nom_piece, consigne, afficher:bool=False):
    """N'envoie que les changements nécessaires, sur une seule connexion HA."""
    if isinstance(consigne, bool) or not isinstance(consigne, (int, float)) or not 5 <= consigne <= 30:
        raise ValueError('La consigne doit être un nombre entre 5 et 30 °C')
    ws = connexion_home_assistant()
    try:
        entity_id = _trouver_climate(ws, nom_piece)
        etat = _etat_climate(ws, entity_id)
        mode = etat.get('state')
        modes = etat.get('attributes', {}).get('hvac_modes', [])
        valeur = etat.get('attributes', {}).get('temperature')
        if valeur is None:
            raise ValueError(f'Consigne actuelle indisponible pour {nom_piece}')
        changer_temperature = abs(float(valeur) - float(consigne)) >= 0.01
        # Ne pas forcer 'heat' si le thermostat fonctionne déjà en mode auto.
        changer_mode = mode == 'off' and 'heat' in modes
        if mode == 'off' and not changer_mode:
            raise ValueError(f'Impossible d’activer le chauffage pour {nom_piece} : mode heat indisponible')
        if not changer_mode and not changer_temperature:
            if afficher: print(f'{nom_piece} : consigne déjà correcte, aucune commande envoyée.')
            return False
        if changer_mode:
            commande_ha(ws, 5, {'type': 'call_service', 'domain': 'climate', 'service': 'set_hvac_mode', 'service_data': {'entity_id': entity_id, 'hvac_mode': 'heat'}})
        if changer_temperature:
            commande_ha(ws, 6, {'type': 'call_service', 'domain': 'climate', 'service': 'set_temperature', 'service_data': {'entity_id': entity_id, 'temperature': float(consigne)}})
        if afficher:  print(f'{nom_piece} : consigne demandée {consigne:.1f} °C à Home Assistant')
        return True
    finally:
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

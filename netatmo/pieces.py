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
    piece = next((p for p in liste_pieces() if p['piece'].casefold() == nom_piece.casefold()), None)
    if piece is None:
        raise ValueError(f'Pièce Netatmo introuvable : {nom_piece}')
    maintenant = int(time.time())
    params = {'home_id': piece['home_id'], 'room_id': piece['room_id'], 'scale': '30min', 'type': 'temperature', 'date_begin': maintenant - heures * 3600, 'date_end': maintenant, 'limit': 1024, 'optimize': False, 'real_time': True}
    mesures = []
    for timestamp, valeurs in api('getroommeasure', params).items():
        try:
            temperature = float(valeurs[0])
            timestamp = int(timestamp)
            mesures.append({'heure': datetime.fromtimestamp(timestamp).strftime('%d/%m/%Y %H:%M'), 'timestamp': timestamp, 'temperature': temperature})
        except (ValueError, TypeError, IndexError, KeyError):
            continue
    mesures.sort(key=lambda x: x['timestamp'])
    return {'piece': nom_piece, 'mesures': mesures}

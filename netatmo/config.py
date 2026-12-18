from pathlib import Path
HA_URL = ''
TOKEN = ''
NETATMO_API_URL = 'https://api.netatmo.com/api'
CORRESPONDANCE_PIECES = {}
PIECES_NETATMO = []
BASE = Path(__file__).resolve().parent.parent

def configurer(ha_url, token):
    global HA_URL, TOKEN
    HA_URL, TOKEN = ha_url, token

def chemin_json(fichier):
    return (BASE / fichier).resolve()

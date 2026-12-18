import os
HA_URL = ""
TOKEN = ""
NETATMO_API_URL = "https://api.netatmo.com/api"
CORRESPONDANCE_PIECES = {}

def configurer(ha_url, token):
    global HA_URL, TOKEN
    HA_URL, TOKEN = ha_url, token

def chemin_json(fichier):
    """Résout un JSON relatif au dossier de main.py (répertoire de lancement)."""
    return os.path.abspath(fichier)

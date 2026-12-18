import os
import requests
from . import config

def api(endpoint, params=None):
    token = "67684f6a50f9cffbfa0b3d9f|24720fb5d2ef2a00631685e5e66abbc9"
    REFRSH_TOKEN = "67684f6a50f9cffbfa0b3d9f|5f28b6f90dd95a4db524604e5c5d46d3"
    if not token:
        raise RuntimeError("Définir NETATMO_ACCESS_TOKEN dans l'environnement")
    response = requests.get(f"{config.NETATMO_API_URL}/{endpoint}", headers={"Authorization": f"Bearer {token}"}, params=params, timeout=20)
    response.raise_for_status()
    resultat = response.json()
    if resultat.get("status") != "ok":
        raise RuntimeError(f"Erreur API Netatmo : {resultat}")
    return resultat.get("body", {})

import json
import websocket
from . import config

def connexion_home_assistant():
    url = config.HA_URL.rstrip("/")
    if url.startswith("https://"):
        url = "wss://" + url[8:]
    elif url.startswith("http://"):
        url = "ws://" + url[7:]
    if not url.endswith("/api/websocket"):
        url += "/api/websocket"
    ws = websocket.create_connection(url, timeout=15)
    try:
        if json.loads(ws.recv()).get("type") != "auth_required":
            raise RuntimeError("Authentification WebSocket impossible")
        ws.send(json.dumps({"type": "auth", "access_token": config.TOKEN}))
        if json.loads(ws.recv()).get("type") != "auth_ok":
            raise RuntimeError("Authentification Home Assistant refusée")
        return ws
    except Exception:
        ws.close()
        raise

def commande_ha(ws, identifiant, commande):
    ws.send(json.dumps({**commande, "id": identifiant}))
    while True:
        reponse = json.loads(ws.recv())
        if reponse.get("id") == identifiant:
            if not reponse.get("success", False):
                raise RuntimeError(f"Erreur Home Assistant : {reponse}")
            return reponse.get("result")

def liste_appareils(afficher:bool = False):
    ws = connexion_home_assistant()
    try:
        appareils = commande_ha(ws, 1, {"type": "config/device_registry/list"})
    finally:
        ws.close()
    if afficher:
        for appareil in appareils:
            print({"nom": appareil.get("name"), "fabricant": appareil.get("manufacturer"), "modele": appareil.get("model"), "area_id": appareil.get("area_id"), "identifiants": appareil.get("identifiers")})
    return appareils

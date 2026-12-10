"""ce fichier contient les fonctions communiquant avec home assistant"""

import requests
import websocket
import json

# HA_URL = "http://127.0.0.1:8123"

HA_URL = "http://89.92.164.147:49152"
# Jeton d'accès longue durée
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiI4YzAzYmQ1YzAwMDU0NWEzYmJmOTE2NDE1Y2YxZWZjYiIsImlhdCI6MTc5NjkwNzk3OSwiZXhwIjoyMTEyMjY3OTc5fQ.bX34GN7eq_2uYNZhavj7tZZpVo1bjXouF9Z1hpgCTt0"
# Entité à lire
list_utilisateur = "input_select.utilisateur"
headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}



class Liste_deroulante:
    def __init__(self,nom_friendly):
        """Classe représentant une liste déroulante dans Home Assistant."""
        self.nom_friendly = nom_friendly
        self.nom_entite = self.trouve_nom_entite()


    def trouve_nom_entite(self) -> str:
        """
        Trouve le nom de l'entité correspondant au nom friendly donné.
        
        :return: Le nom de l'entité correspondant au nom friendly.
        """
        response = requests.get(
            f"{HA_URL}/api/states",
            headers=headers,
            timeout=10  
        )
        response.raise_for_status()
        entites = response.json()
        for entite in entites:
            if entite["entity_id"].startswith("input_select.") and entite["attributes"].get("friendly_name") == self.nom_friendly:
                return entite["entity_id"]
        raise ValueError(f"Aucune entité trouvée pour le nom friendly '{self.nom_friendly}'")


    def options_actif(self) -> str:
        """
        Récupère l'option actuellement sélectionnée dans la liste déroulante.

        :return: L'option actuellement sélectionnée.
        """
        response = requests.get(
            f"{HA_URL}/api/states/{self.nom_entite}",
            headers=headers,
            timeout=10  
        )
        response.raise_for_status()
        data = response.json()
        return data["state"]  


    def liste_options(self) -> list:
        """
        liste les options disponibles dans la liste déroulante.

        :return: Une liste des options disponibles.
        """
        response = requests.get(
            f"{HA_URL}/api/states/{self.nom_entite}",
            headers=headers,
            timeout=10  
        )
        response.raise_for_status()
        data = response.json()
        return data["attributes"]["options"]


def liste_pieces() -> list:
    """
    Récupère la liste des pièces de Home Assistant via WebSocket.
    """
    ws_url = HA_URL.replace("https://", "wss://")
    ws_url = ws_url.replace("http://", "ws://")
    ws_url += "/api/websocket"
    ws = websocket.create_connection(ws_url, timeout=10)
    # Réception du message initial
    message = json.loads(ws.recv())
    # Authentification
    ws.send(json.dumps({
        "type": "auth",
        "access_token": TOKEN
    }))
    auth_response = json.loads(ws.recv())
    # Demande de la liste des pièces
    ws.send(json.dumps({
        "id": 1,
        "type": "config/area_registry/list"
    }))
    response = json.loads(ws.recv())
    ws.close()
    return response["result"]


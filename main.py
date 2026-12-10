import home_assistant_com as com
import requests
import time
import json
import websocket

# HA_URL = "http://127.0.0.1:8123"


# Adresse de Home Assistant
HA_URL = "http://89.92.164.147:49152"
# Jeton d'accès longue durée
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiI4YzAzYmQ1YzAwMDU0NWEzYmJmOTE2NDE1Y2YxZWZjYiIsImlhdCI6MTc5NjkwNzk3OSwiZXhwIjoyMTEyMjY3OTc5fQ.bX34GN7eq_2uYNZhavj7tZZpVo1bjXouF9Z1hpgCTt0"


# Entité à lire
list_utilisateur = "input_select.utilisateur"

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}


def get_rooms():
    """
    Récupère la liste des pièces de Home Assistant via WebSocket.
    """

    ws_url = HA_URL.replace("https://", "wss://")
    ws_url = ws_url.replace("http://", "ws://")
    ws_url += "/api/websocket"

    ws = websocket.create_connection(ws_url, timeout=10)

    try:
        # Réception du message initial
        message = json.loads(ws.recv())

        if message["type"] != "auth_required":
            raise Exception("Authentification WebSocket inattendue")

        # Authentification
        ws.send(json.dumps({
            "type": "auth",
            "access_token": TOKEN
        }))

        auth_response = json.loads(ws.recv())

        if auth_response["type"] != "auth_ok":
            raise Exception("Échec de l'authentification WebSocket")

        # Demande de la liste des pièces
        ws.send(json.dumps({
            "id": 1,
            "type": "config/area_registry/list"
        }))

        response = json.loads(ws.recv())

        if not response.get("success"):
            raise Exception(f"Erreur Home Assistant : {response}")

        areas = response["result"]

        print("\nPièces de la maison :")

        for area in areas:
            print(f"- {area['name']} (ID: {area['area_id']})")

        return areas

    finally:
        ws.close()



def main():
    print("Surveillance démarrée...")
    print(get_rooms())
    liste_utilisateur = com.Liste_deroulante("utilisateur")
    while True:
        old_utilisateur_actif = utilisateur_acitf
        utilisateur_acitf = liste_utilisateur.options_actif()
        if utilisateur_acitf != old_utilisateur_actif:
            print(utilisateur_acitf)
        time.sleep(1)

if __name__ == "__main__":
    main()
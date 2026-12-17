"""ce fichier contient les fonctions communiquant avec home assistant"""

import requests
import websocket
import json
import threading
import time

HA_URL_L = "http://192.168.1.17:8124"
HA_URL_W = "http://82.232.145.220:18123"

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
        self.option_active = self.options_actif()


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
        

    def forcer_option(self, option: str) -> None:
        """
        Force la sélection d'une option dans Home Assistant.

        :param option: Option à sélectionner.
        """
        if option not in self.liste_options():
            raise ValueError(f"Option '{option}' inexistante dans la liste.")

        response = requests.post(
            f"{HA_URL}/api/services/input_select/select_option",
            headers=headers,
            json={
                "entity_id": self.nom_entite,
                "option": option
            },
            timeout=10
        )
        response.raise_for_status()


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


    def nouvelle_option_active(self) -> bool:
        """
        vérifie si il y a une nouvelle option active et met à jour la variable interne
        """
        new_option_active = self.options_actif()
        if new_option_active != self.option_active:
            self.option_active = new_option_active
            return True
        return False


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



def lire_entitee_texte(nom: str) -> str:

    response = requests.get(
        f"{HA_URL}/api/states/{nom}",
        headers=headers,
        timeout=10
    )

    response.raise_for_status()

    return response.json()["state"]




def ecris_entitee_texte(nom: str, text: str) -> None:
    response = requests.post(
        f"{HA_URL}/api/services/input_text/set_value",
        headers=headers,
        json={
            "entity_id": nom,
            "value": text
        },
        timeout=10
    )
    response.raise_for_status()



"""

Variables globales pour main

"""

HA_URL = None
liste_utilisateur = None
liste_etat = None
liste_jour = None
nouveau_programme = None


def initialiser(mode: str) -> None:
    """Configure l'URL/le token puis crée les listes déroulantes.
    À appeler AVANT toute autre utilisation du module."""
    global HA_URL
    global liste_utilisateur, liste_etat, liste_jour
    if mode == "W":
        HA_URL = HA_URL_W
    elif mode == "L":
        HA_URL = HA_URL_L
    # maintenant que HA_URL est bon, on peut créer les listes
    liste_utilisateur = Liste_deroulante("utilisateur")
    liste_etat = Liste_deroulante("etat")
    liste_jour = Liste_deroulante("jour")

"""

DEMON

"""

class Demon(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.new_utilisateur_actif = False
        self.new_etat_actif = False
        self.new_jour_actif = False

    def run(self):
        while True:
            # vérifie si l'utilisateur actif a changé
            if liste_utilisateur.nouvelle_option_active():
                self.new_utilisateur_actif = True
            if liste_etat.nouvelle_option_active():
                self.new_etat_actif = True
            if liste_jour.nouvelle_option_active():
                self.new_jour_actif = True
            nouveau_programme = self.serveur.nouveau_programme

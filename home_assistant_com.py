"""ce fichier contient les fonctions communiquant avec home assistant"""


import json
import requests
import websocket
import json
import threading
import time
import netatmo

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



def liste_pieces(afficher : bool = False) -> list:
    """
    Récupère et affiche la liste des pièces Home Assistant.
    """

    ws_url = HA_URL.replace("https://", "wss://")
    ws_url = ws_url.replace("http://", "ws://")
    ws_url += "/api/websocket"

    ws = websocket.create_connection(ws_url, timeout=10)

    try:
        json.loads(ws.recv())

        ws.send(json.dumps({
            "type": "auth",
            "access_token": TOKEN
        }))

        auth_response = json.loads(ws.recv())

        if auth_response.get("type") != "auth_ok":
            raise Exception("Authentification échouée")

        ws.send(json.dumps({
            "id": 1,
            "type": "config/area_registry/list"
        }))

        response = json.loads(ws.recv())

        if not response.get("success"):
            raise Exception(f"Erreur Home Assistant : {response}")

        resultat = response["result"]

        # Affichage
        if afficher:
            print("\n" + "=" * 75)
            print("                  PIÈCES HOME ASSISTANT")
            print("=" * 75)

            if not resultat:
                print("Aucune pièce trouvée.")

            for piece in resultat:
                print(f"\n🏠 {piece.get('name', 'Sans nom')}")
                print("-" * 75)
                print(f"  ID          : {piece.get('area_id')}")
                print(f"  Icône       : {piece.get('icon') or 'Aucune'}")
                print(f"  Floor ID    : {piece.get('floor_id') or 'Aucun'}")
                print(f"  Labels      : {piece.get('labels') or 'Aucun'}")

            print("\n" + "=" * 75)
            print(f"Nombre de pièces : {len(resultat)}")
            print("=" * 75 + "\n")

        return resultat

    finally:
        ws.close()



def liste_appareils(afficher : bool = False) -> list:
    """
    Récupère tous les appareils Home Assistant
    et affiche intégralement leurs informations.
    """

    ws_url = HA_URL.replace("https://", "wss://")
    ws_url = ws_url.replace("http://", "ws://")
    ws_url += "/api/websocket"

    ws = websocket.create_connection(ws_url, timeout=10)

    try:
        json.loads(ws.recv())

        ws.send(json.dumps({
            "type": "auth",
            "access_token": TOKEN
        }))

        auth_response = json.loads(ws.recv())

        if auth_response.get("type") != "auth_ok":
            raise Exception("Authentification échouée")

        ws.send(json.dumps({
            "id": 1,
            "type": "config/device_registry/list"
        }))

        response = json.loads(ws.recv())

        if not response.get("success"):
            raise Exception(f"Erreur Home Assistant : {response}")

        resultat = response["result"]
        if afficher:
            # Affichage intégral et lisible
            print("\n" + "═" * 100)
            print("                    LISTE DES APPAREILS HOME ASSISTANT")
            print("═" * 100)

            for index, appareil in enumerate(resultat, 1):

                nom = appareil.get("name_by_user") or appareil.get("name")

                print(f"\n┌── APPAREIL {index} : {nom}")
                print("│")

                for cle, valeur in appareil.items():

                    # Affichage des valeurs imbriquées
                    if isinstance(valeur, (dict, list)):
                        valeur_affichee = json.dumps(
                            valeur,
                            indent=4,
                            ensure_ascii=False
                        )

                        lignes = valeur_affichee.splitlines()

                        print(f"│  {cle} :")

                        for ligne in lignes:
                            print(f"│      {ligne}")

                    else:
                        print(f"│  {cle:<30} : {valeur}")

                print("│")
                print("└" + "─" * 98)

            print("\n" + "═" * 100)
            print(f"TOTAL : {len(resultat)} appareils")
            print("═" * 100 + "\n")

        return resultat

    finally:
        ws.close()


def lire_tous_les_etats():
    """Récupère tous les états Home Assistant en une seule requête."""

    response = requests.get(
        f"{HA_URL}/api/states",
        headers=headers,
        timeout=10
    )

    response.raise_for_status()

    return response.json()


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


class Bouton():
    def __init__(self,nom):
            self.nom = nom
            self.etat = lire_entitee_texte(nom)

    def bouton_cliquee(self) -> bool:
            nouvel_etat = lire_entitee_texte(self.nom)

            if nouvel_etat != self.etat:

                # Mémoriser le nouvel état
                self.etat = nouvel_etat
                return True
            else:
                return False

"""

Variables globales pour main

"""

HA_URL = None
liste_utilisateur = None
liste_etat = None
bp_actualiser_json = None


def initialiser(mode: str) -> None:
    """Configure l'URL/le token puis crée les listes déroulantes.
    À appeler AVANT toute autre utilisation du module."""
    global HA_URL
    global liste_utilisateur, liste_etat, liste_jour, bp_actualiser_json
    if mode == "W":
        HA_URL = HA_URL_W
    elif mode == "L":
        HA_URL = HA_URL_L
    netatmo.HA_URL = HA_URL
    netatmo.TOKEN = TOKEN
    netatmo.initialise_correspondance_pieces()
    # maintenant que HA_URL est bon, on peut créer les listes
    liste_utilisateur = Liste_deroulante("utilisateur")
    liste_etat = Liste_deroulante("etat")
    bp_actualiser_json = Bouton("input_button.actualiser_json")
"""

DEMON

"""

class Demon(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.new_utilisateur_actif = False
        self.new_etat_actif = False
        self.click_actualiser_json = False

    def run(self):
        while True:
            # vérifie si l'utilisateur actif a changé
            if liste_utilisateur.nouvelle_option_active():
                self.new_utilisateur_actif = True
            if liste_etat.nouvelle_option_active():
                self.new_etat_actif = True
            if bp_actualiser_json.bouton_cliquee():
                self.click_actualiser_json = True

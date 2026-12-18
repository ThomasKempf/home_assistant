
import requests
import time
from datetime import datetime, timedelta
import websocket
import json

# Token OAuth Netatmo (pas le token Home Assistant)
NETATMO_ACCESS_TOKEN = "67684f6a50f9cffbfa0b3d9f|24720fb5d2ef2a00631685e5e66abbc9"
REFRSH_TOKEN = "67684f6a50f9cffbfa0b3d9f|5f28b6f90dd95a4db524604e5c5d46d3"
NETATMO_API = "https://api.netatmo.com/api"

HA_URL = None
TOKEN = None

def api(endpoint, params=None):
    """Appel à l'API officielle Netatmo."""

    response = requests.get(
        f"{NETATMO_API}/{endpoint}",
        headers={
            "Authorization": f"Bearer {NETATMO_ACCESS_TOKEN}"
        },
        params=params or {},
        timeout=15
    )

    response.raise_for_status()
    data = response.json()

    if data.get("status") != "ok":
        raise Exception(f"Erreur Netatmo : {data}")

    return data.get("body", {})


def liste_pieces():
    """Récupère les maisons et leurs pièces."""

    data = api("homesdata")

    resultat = []

    for maison in data.get("homes", []):
        for piece in maison.get("rooms", []):
            resultat.append({
                "maison": maison.get("name"),
                "home_id": maison.get("id"),
                "piece": piece.get("name"),
                "room_id": piece.get("id")
            })

    return resultat


def temperature_piece(nom_piece, heures=3):
    """
    Récupère les températures historiques d'une pièce
    via getroommeasure.

    Résolution : 30 minutes.
    """

    pieces = liste_pieces()

    piece = next(
        (
            p for p in pieces
            if p["piece"].casefold() == nom_piece.casefold()
        ),
        None
    )

    if not piece:
        raise Exception(f"Pièce introuvable : {nom_piece}")

    maintenant = int(time.time())
    debut = int((datetime.now() - timedelta(hours=heures)).timestamp())

    data = api(
        "getroommeasure",
        {
            "home_id": piece["home_id"],
            "room_id": piece["room_id"],
            "scale": "30min",
            "type": "temperature",
            "date_begin": debut,
            "date_end": maintenant,
            "limit": 1024,
            "optimize": False,
            "real_time": True
        }
    )
    print("Pièce sélectionnée :", piece)
    print("Réponse Netatmo :", data)
    mesures = []

    for timestamp, valeur in data.items():

        if not valeur or valeur[0] is None:
            continue

        timestamp = int(timestamp)
        temperature = float(valeur[0])

        mesures.append({
            "heure": datetime.fromtimestamp(timestamp).strftime("%H:%M"),
            "timestamp": timestamp,
            "temperature": round(temperature, 1)
        })

    mesures.sort(key=lambda x: x["timestamp"])

    mesures.sort(key=lambda x: x["timestamp"])

    return {
        "piece": nom_piece,
        "mesures": mesures,
        "derniere_mesure": mesures[-1] if mesures else None
    }


def liste_appareils(afficher: bool = False):
    """
    Liste les Smart Valves et Smart Thermostat Netatmo
    et affiche un résumé lisible dans la console.
    """

    ws_url = HA_URL.replace("https://", "wss://")
    ws_url = ws_url.replace("http://", "ws://")
    ws_url += "/api/websocket"

    ws = websocket.create_connection(ws_url, timeout=10)

    def requete(ws, id, type):
        ws.send(json.dumps({"id": id, "type": type}))

        while True:
            response = json.loads(ws.recv())

            if response.get("id") == id:
                if not response.get("success"):
                    raise Exception(f"Erreur HA : {response}")
                return response["result"]

    try:
        # Authentification
        json.loads(ws.recv())

        ws.send(json.dumps({
            "type": "auth",
            "access_token": TOKEN
        }))

        auth = json.loads(ws.recv())

        if auth.get("type") != "auth_ok":
            raise Exception("Authentification échouée")

        appareils = requete(ws, 1, "config/device_registry/list")
        entites = requete(ws, 2, "config/entity_registry/list")
        etats = requete(ws, 3, "get_states")

        etats_dict = {
            e["entity_id"]: e for e in etats
        }

        modeles_netatmo = {
            "Smart Valve",
            "Smart Thermostat"
        }

        resultat = []

        for appareil in appareils:

            if (
                appareil.get("manufacturer") != "Netatmo"
                or appareil.get("model") not in modeles_netatmo
            ):
                continue

            device_id = appareil["id"]

            entites_appareil = [
                e for e in entites
                if e.get("device_id") == device_id
            ]

            caracteristiques = {}

            for entite in entites_appareil:
                entity_id = entite["entity_id"]
                etat = etats_dict.get(entity_id)

                if etat:
                    caracteristiques[entity_id] = {
                        "nom": etat.get("attributes", {}).get("friendly_name"),
                        "valeur": etat.get("state"),
                        "unite": etat.get("attributes", {}).get("unit_of_measurement"),
                        "device_class": etat.get("attributes", {}).get("device_class"),
                        "attributs": etat.get("attributes", {})
                    }

            resultat.append({
                "nom": appareil.get("name"),
                "modele": appareil.get("model"),
                "id": device_id,
                "piece": appareil.get("area_id"),
                "entites": caracteristiques
            })

        if afficher:

            print("\n" + "=" * 100)
            print("                 NETATMO - ÉTAT DES APPAREILS")
            print("=" * 100)

            for appareil in resultat:

                entites = appareil["entites"]

                def trouver(cle):
                    for entity_id, info in entites.items():
                        if cle in entity_id:
                            return info
                    return {}

                climate = next(
                    (
                        info for entity_id, info in entites.items()
                        if entity_id.startswith("climate.")
                    ),
                    {}
                )

                attributs = climate.get("attributs", {})
                print(f"\n--- ATTRIBUTS CLIMATE : {appareil['nom']} ---")
                print(json.dumps(attributs, indent=4, ensure_ascii=False))
                temperature = attributs.get("current_temperature", "?")
                consigne = attributs.get("temperature", "?")
                mode = attributs.get("preset_mode", "?")
                fonctionnement = attributs.get("hvac_action", "?")
                programme = attributs.get("selected_schedule", "?")

                chauffage = trouver("heating_power_request").get("valeur", "?")
                batterie = trouver("battery").get("valeur", "?")

                type_appareil = appareil["modele"]

                print(f"\n🏠 {appareil['nom']} ({type_appareil})")
                print("-" * 100)

                print(f"  Température actuelle : {temperature} °C")
                print(f"  Température consigne : {consigne} °C")
                print(f"  Mode                 : {mode}")
                print(f"  Fonctionnement       : {fonctionnement}")
                print(f"  Demande chauffage    : {chauffage} %")
                print(f"  Batterie             : {batterie} %")
                print(f"  Programme            : {programme}")

                print("\n  Détail des entités :")

                for entity_id, info in entites.items():
                    valeur = info["valeur"]
                    unite = info["unite"] or ""

                    print(
                        f"    {entity_id:<65} "
                        f"{valeur} {unite}"
                    )

            nb_vannes = sum(
                1 for a in resultat if a["modele"] == "Smart Valve"
            )

            nb_thermostats = sum(
                1 for a in resultat if a["modele"] == "Smart Thermostat"
            )

            print("\n" + "=" * 100)
            print(f"Nombre de Smart Valves détectées     : {nb_vannes}")
            print(f"Nombre de Smart Thermostat détectés   : {nb_thermostats}")
            print(f"Nombre total d'appareils              : {len(resultat)}")
            print("=" * 100 + "\n")

        return resultat

    finally:
        ws.close()
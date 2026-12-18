import json
from . import config
from .home_assistant import connexion_home_assistant, commande_ha
from .pieces import liste_pieces

def initialise_correspondance_pieces(fichier="home_assistant.json", afficher:bool = False):
    ws = connexion_home_assistant()
    try:
        appareils = commande_ha(ws, 1, {"type": "config/device_registry/list"})
        zones = commande_ha(ws, 2, {"type": "config/area_registry/list"})
    finally:
        ws.close()
    pieces_netatmo = liste_pieces()
    zones_dict = {z["area_id"]: z["name"] for z in zones if z.get("area_id") and z.get("name")}
    noms_pieces_json = {}
    chemin = config.chemin_json(fichier)
    try:
        with open(chemin, encoding="utf-8") as f:
            noms_pieces_json = {nom.casefold(): nom for nom in json.load(f).get("maison", {})}
    except FileNotFoundError:
        pass
    correspondance = {}
    for appareil in appareils:
        if appareil.get("manufacturer") != "Netatmo":
            continue
        identifiants = {str(i[1]) for i in appareil.get("identifiers", []) if isinstance(i, (list, tuple)) and len(i) > 1}
        piece_trouvee = next((p for p in pieces_netatmo if str(p.get("room_id", "")) in identifiants or identifiants.intersection(map(str, p.get("module_ids", [])))), None)
        if piece_trouvee is None:
            continue
        nom_zone = zones_dict.get(appareil.get("area_id"))
        if nom_zone:
            correspondance[noms_pieces_json.get(nom_zone.casefold(), nom_zone)] = piece_trouvee["piece"]
    config.CORRESPONDANCE_PIECES.clear()
    config.CORRESPONDANCE_PIECES.update(correspondance)
    if afficher:
        print("\nCORRESPONDANCE DES PIECES :")
        print(json.dumps(correspondance, indent=4, ensure_ascii=False))
    return config.CORRESPONDANCE_PIECES

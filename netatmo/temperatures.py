import json
import os
from datetime import datetime
from . import config
from .pieces import temperature_piece

def lire_temperature(nom_piece, historique=1):
    if not isinstance(historique, int) or historique < 1:
        raise ValueError('historique doit être supérieur à 0')
    nom_netatmo = config.CORRESPONDANCE_PIECES.get(nom_piece)
    if not nom_netatmo:
        raise ValueError(f'Aucune correspondance Netatmo pour la pièce HA : {nom_piece}')
    mesures = temperature_piece(nom_netatmo, heures=24)['mesures'][-historique:]
    return list(reversed(mesures))

def actualise_temperature(fichier='home_assistant.json', afficher=False):
    chemin = config.chemin_json(fichier)
    with open(chemin, encoding='utf-8') as f:
        donnees = json.load(f)
    for nom_piece, informations in donnees['maison'].items():
        try:
            mesures = lire_temperature(nom_piece, historique=1)
            if mesures:
                temperature = mesures[0]['temperature']
                date_mesure = datetime.fromtimestamp(mesures[0]['timestamp']).strftime('%H:%M')
                informations['temperature_actuel'] = temperature
                informations['date_mesure'] = date_mesure
                if afficher:
                    print(f'{nom_piece:<25} : {temperature:.1f} °C à {date_mesure}')
            elif afficher:
                print(f'{nom_piece:<25} : aucune mesure disponible')
        except Exception as e:
            print(f'{nom_piece:<25} : erreur - {e}')
    temporaire = chemin.with_suffix(chemin.suffix + '.tmp')
    try:
        with open(temporaire, 'w', encoding='utf-8') as f:
            json.dump(donnees, f, indent=4, ensure_ascii=False)
        os.replace(temporaire, chemin)
    finally:
        if temporaire.exists():
            temporaire.unlink()
    return donnees

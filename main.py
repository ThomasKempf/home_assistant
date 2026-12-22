import home_assistant_com as com
from json_management import JsonManager
import json_management as jsm
import json
from serveur import Serveur
import argparse
from threading import Thread
import chauffage
import time
from datetime import datetime, timedelta


def boucle_chauffage(serveur):
    """
    Active le chauffage toutes les 5 minutes.
    """
    attend = False


    while True:
        if attend == False:
            temp_initial = time.time()
            prochain_temps = (int(temp_initial // 300) + 1) * 300
            print("prochain ", prochain_temps)
            attend = True
            try:
                jsm.modifier_mise_a_jour(" en cours")
                serveur.actualiser_planning()
                print("demarre cycle chauffage", flush=True)
                chauffage.actualise_mode_manuel()
                chauffage.actualise_temperature()
                chauffage.actualiser_consigne()
                chauffage.envoyer_chauffage_a_HA()
                serveur.actualiser_page_manuel()
                heure_prochaine = datetime.fromtimestamp(prochain_temps).strftime("%H:%M")
                jsm.modifier_mise_a_jour(f" {heure_prochaine}")
                print("fin cycle chauffage", flush=True)
                # ecris dans json["mise_a_jour"] = "a 13:12" heure de la prochaine mise à jour
            except Exception as e:
                print(f"Erreur actualisation chauffage : {e}")
        elif attend == True:
            print("attend 2s", time.time())
            time.sleep(2)
            if time.time() >= prochain_temps:
                attend = False
                pass
            print(serveur.modification_manuelle)
            if serveur.modification_manuelle:
                print("hello")
                attend = False
                serveur.modification_manuelle = False
                pass


def main():
    # argument manager
    parser = argparse.ArgumentParser(description="Synchronisation Home Assistant")
    parser.add_argument("mode", choices=["W", "L"], help="Mode de démarrage : W ou L")
    args = parser.parse_args()
    com.initialiser(args.mode)   # configure URL/token + crée les listes
    file = JsonManager()
    demon = com.Demon()
    demon.start()
    serveur = Serveur(args.mode)
    thread_serveur = Thread(
        target=serveur.demarrer,
        daemon=True
    )
    thread_serveur.start()
    com.netatmo.initialiser_correspondance_climate()
    serveur.actualiser_planning()
    thread_chauffage = Thread(
        target=boucle_chauffage,
        args=(serveur,),
        daemon=True
    )
    thread_chauffage.start()
    print("finish initialisation")
    while True:
        if demon.click_actualiser_json:
            file.actualiser_json()
            demon.click_actualiser_json = False

        

if __name__ == "__main__":
    main()
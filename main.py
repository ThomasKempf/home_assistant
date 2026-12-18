import home_assistant_com as com
from json_management import JsonManager
import json
from serveur import Serveur
import argparse
from threading import Thread
import chauffage


import time
from threading import Thread

def boucle_chauffage():
    """
    Active le chauffage toutes les 5 minutes.
    """
    intervalle = 60
    prochaine_execution = time.monotonic()

    while True:
        try:
            print(time.time())
            print("actualise consgine")
            chauffage.actualiser_consigne()
            print("donne les ordres")
            chauffage.envoyer_chauffage_a_HA(afficher=True)
            print("actualise")

        except Exception as e:
            print(f"Erreur actualisation chauffage : {e}")

        prochaine_execution += intervalle
        attente = prochaine_execution - time.monotonic()

        if attente > 0:
            time.sleep(attente)
        else:
            print("Attention : traitement trop long, retard d'exécution")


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
    etat = file.lire_etat_utilisateur(com.liste_utilisateur.option_active)
    com.liste_etat.forcer_option(etat)
    # écrire liste des pièces dans HA
    liste_piece = com.liste_pieces()
    com.netatmo.actualise_temperature()
    liste_noms_pieces = [piece["name"] for piece in liste_piece]
    json_pieces = json.dumps(liste_noms_pieces, ensure_ascii=False)
    com.ecris_entitee_texte("input_text.liste_pieces",str(json_pieces))
    serveur.actualiser_planning()
    chauffage.actualiser_consigne()
    thread_chauffage = Thread(target=boucle_chauffage,daemon=True)
    thread_chauffage.start()
    print("finish initialisation")
    while True:
        utilisateur = com.liste_utilisateur.option_active
        if demon.new_utilisateur_actif:
            # ecrire sur home assistant l'état du nouvelle utilisateur
            etat = file.lire_etat_utilisateur(utilisateur)
            com.liste_etat.forcer_option(etat)
            demon.new_utilisateur_actif = False
        if demon.new_etat_actif:
            # ecris dans le json le nouvelle état donné par home assistant
            etat = com.liste_etat.option_active
            file.ecrire_etat_utilisateur(utilisateur, etat)
            demon.new_etat_actif = False
            serveur.actualiser_planning()

        

if __name__ == "__main__":
    main()
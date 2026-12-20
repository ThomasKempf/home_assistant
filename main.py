import home_assistant_com as com
from json_management import JsonManager
import json
from serveur import Serveur
import argparse
from threading import Thread
import chauffage
import time
from datetime import datetime, timedelta


def boucle_chauffage():
    """
    Vérifie l'heure toutes les 10 secondes.

    Exécute le chauffage toutes les 5 minutes :
    00:00, 00:05, 00:10, etc.

    Enregistre l'heure du prochain cycle dans
    home_assistant.json -> mise_a_jour.
    """

    fichier = "home_assistant.json"

    # Mémoriser le dernier cycle exécuté
    dernier_cycle = None

    print("Boucle chauffage initialisée", flush=True)

    while True:

        # Récupérer l'heure actuelle
        maintenant = datetime.now()

        # Calculer le début du créneau actuel de 5 minutes
        cycle_actuel = maintenant.replace(
            minute=(maintenant.minute // 5) * 5,
            second=0,
            microsecond=0
        )

        # Calculer le prochain cycle
        prochaine_execution = cycle_actuel + timedelta(minutes=5)

        # Vérifier si le cycle actuel doit être exécuté
        if (
            maintenant.minute % 5 == 0
            and dernier_cycle != cycle_actuel
        ):

            # Mémoriser le cycle pour éviter une double exécution
            dernier_cycle = cycle_actuel

            # Enregistrer l'heure du prochain cycle dans le JSON
            try:
                with open(fichier, "r", encoding="utf-8") as f:
                    donnees = json.load(f)

                donnees["mise_a_jour"] = prochaine_execution.strftime("%H:%M")

                with open(fichier, "w", encoding="utf-8") as f:
                    json.dump(
                        donnees,
                        f,
                        indent=4,
                        ensure_ascii=False
                    )

            except Exception as e:
                print(f"Erreur mise à jour JSON : {e}")

            # Exécuter le cycle de chauffage
            try:
                print("demarre cycle chauffage", flush=True)

                com.netatmo.actualise_temperature()
                chauffage.actualiser_consigne()
                chauffage.envoyer_chauffage_a_HA()

                print("fin cycle chauffage", flush=True)

            except Exception as e:
                print(f"Erreur actualisation chauffage : {e}")

        # Attendre 10 secondes avant de vérifier à nouveau
        print("10s")
        time.sleep(10)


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
    com.netatmo.initialiser_correspondance_climate()
    liste_piece = com.liste_pieces()
    com.netatmo.actualise_temperature()
    liste_noms_pieces = [piece["name"] for piece in liste_piece]
    json_pieces = json.dumps(liste_noms_pieces, ensure_ascii=False)
    com.ecris_entitee_texte("input_text.liste_pieces",str(json_pieces))
    serveur.actualiser_planning()
    chauffage.actualiser_consigne()
    thread_chauffage = Thread(target=boucle_chauffage,daemon=True)
    thread_chauffage.start()
    print("Thread chauffage démarré :", thread_chauffage.is_alive())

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
        if demon.click_actualiser_json:
            file.actualiser_json()
            demon.click_actualiser_json = False

        

if __name__ == "__main__":
    main()
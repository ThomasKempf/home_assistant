import home_assistant_com as com
from json_management import JsonManager
import time

def main():
    file = JsonManager()

    demon = com.Demon()
    demon.start()
    etat = file.lire_etat_utilisateur(com.liste_utilisateur.option_active)
    com.liste_etat.forcer_option(etat)
    while True:
        utilisateur = com.liste_utilisateur.option_active
        if demon.new_utilisateur_actif:
            # ecrire sur home assistant l'état du nouvelle utilisateur
            etat = file.lire_etat_utilisateur(utilisateur)
            com.liste_etat.forcer_option(etat)
            demon.new_utilisateur_actif = False
            print(utilisateur, etat)
        if demon.new_etat_actif:
            # ecris dans le json le nouvelle état donné par home assistant
            etat = com.liste_etat.option_active
            file.ecrire_etat_utilisateur(utilisateur, etat)
            demon.new_etat_actif = False
            print(utilisateur, etat)
        if demon.new_jour_actif:
            # met l'affichage à jour avec le nouveau jour
            print(com.liste_jour.option_active)
            demon.new_jour_actif = False

        

if __name__ == "__main__":
    main()
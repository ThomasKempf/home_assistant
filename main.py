import home_assistant_com as com
import time

def main():
    print("Surveillance démarrée...")
    liste_utilisateur = com.Liste_deroulante("utilisateur")
    old_utilisateur_actif = liste_utilisateur.options_actif()
    while True:
        utilisateur_acitf = liste_utilisateur.options_actif()
        if utilisateur_acitf != old_utilisateur_actif:
            print(utilisateur_acitf)
            old_utilisateur_actif = utilisateur_acitf
        time.sleep(1)

if __name__ == "__main__":
    main()
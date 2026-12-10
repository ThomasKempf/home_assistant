"""
ce fichier contient les fonctions permettant de créer et modifier le main json
"""

import json
import home_assistant_com as com


NOM_FICHIER = "home_assistant.json"


class JsonManager:
    def __init__(self):
        if not self.check_json():
            self.creation_json()
        else:
            self.creation_json()


    def check_json(self) -> bool:
        """
        Vérifie si le fichier JSON existe et contient les clés nécessaires.
        Si le fichier n'existe pas, il est créé avec des valeurs par défaut.
        """
        try:
            with open(NOM_FICHIER, "r") as fichier:
                return True
        except (FileNotFoundError, ValueError):
            return False


    def creation_json(self) -> None:
        """
        Crée un fichier JSON vide pour stocker les informations de l'utilisateur.
        """
        liste_utilisateur = com.Liste_deroulante("utilisateur")
        ha = {
            "utilisateur": {},
            "maison": {},
        }
        for nom in enumerate(liste_utilisateur.liste_options()):
            ha['utilisateur'][nom[1]] = {"etat": "absend", "evenements": []}
        print(ha)
        with open(NOM_FICHIER, "w") as fichier:
            json.dump(ha, fichier, indent=4)

test = JsonManager()
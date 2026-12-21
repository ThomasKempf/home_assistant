"""
ce fichier contient les fonctions permettant de créer et modifier le main json
"""

import json
import home_assistant_com as com
from copy import deepcopy


NOM_FICHIER = "home_assistant.json"

TEMPLATE_UTILISATEUR = {"etat": "absent", "evenements": {}}
TEMPLATE_PIECES = {
                "id": None,
                "statue": "dominant",
                "consigne_mini": 7,
                "temperature_actuel": None,
                "date_mesure": None,
                "consigne_python": None,
                "chauffe": False,
                "manuel": False,
                "manuel_fin": None, # date / heur fin forcage
                "manuel_consigne": 7
            }

TEMPLATE_GLOBAL = {
            "mise_a_jour":"00:00",
            "utilisateur": {},
            "maison": {},
        }


class JsonManager:
    def __init__(self):
        if not self.check_json():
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
        # création de la structure de base du fichier JSON
        ha = deepcopy(TEMPLATE_GLOBAL)
        # récupération de la liste des utilisateurs depuis Home Assistant
        liste_utilisateur = com.Liste_deroulante("utilisateur")
        for nom in enumerate(liste_utilisateur.liste_options()):
            ha['utilisateur'][nom[1]] = deepcopy(TEMPLATE_UTILISATEUR)
        # récupération de la liste des pièces depuis Home Assistant
        for area in com.liste_pieces():
            ha['maison'][area['name']] = deepcopy(TEMPLATE_PIECES)
            ha['maison'][area['name']]["id"] = area['area_id']
        # écriture du fichier JSON
        with open(NOM_FICHIER, "w") as fichier:
            json.dump(ha, fichier, indent=4)

    def lire_etat_utilisateur(self, utilisateur: str) -> str:
        """
        Lit l'état d'un utilisateur dans le fichier JSON.

        :param utilisateur: Nom de l'utilisateur.
        :return: État de l'utilisateur.
        """
        with open(NOM_FICHIER, "r") as fichier:
            data = json.load(fichier)
            return data["utilisateur"][utilisateur]["etat"]


    def ecrire_etat_utilisateur(self, utilisateur: str, etat: str) -> None:
        """
        Modifie l'état d'un utilisateur dans le fichier JSON.

        :param utilisateur: Nom de l'utilisateur.
        :param etat: Nouvel état de l'utilisateur.
        """
        with open(NOM_FICHIER, "r", encoding="utf-8") as fichier:
            data = json.load(fichier)
        data["utilisateur"][utilisateur]["etat"] = etat
        with open(NOM_FICHIER, "w", encoding="utf-8") as fichier:
            json.dump(data, fichier, indent=4, ensure_ascii=False)


def modifier_mise_a_jour(valeur):
    """
    Modifie uniquement la clé 'mise_a_jour'
    dans home_assistant.json.
    """

    # Charger le JSON
    with open(NOM_FICHIER, "r", encoding="utf-8") as fichier:
        donnees = json.load(fichier)

    # Modifier la valeur
    donnees["mise_a_jour"] = valeur

    # Sauvegarder le JSON
    with open(NOM_FICHIER, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, indent=4, ensure_ascii=False)


    def actualiser_json(self):
        """
        Synchronise la structure du JSON avec Home Assistant.

        - Ajoute les clés globales manquantes.
        - Ajoute les utilisateurs manquants.
        - Ajoute les pièces manquantes.
        - Conserve toutes les données existantes.
        """

        # ==================================================
        # 1. RECUPERATION DES DONNEES HOME ASSISTANT
        # ==================================================

        liste_utilisateur = com.Liste_deroulante("utilisateur")
        utilisateurs_ha = liste_utilisateur.liste_options()

        liste_pieces = com.liste_pieces()

        # ==================================================
        # 2. CHARGEMENT DU JSON
        # ==================================================

        with open(NOM_FICHIER, "r", encoding="utf-8") as fichier:
            ha = json.load(fichier)

        # ==================================================
        # 3. VERIFICATION DES CLES GLOBALES
        # ==================================================

        for cle, valeur in TEMPLATE_GLOBAL.items():

            # Ajouter uniquement les clés absentes
            if cle not in ha:
                ha[cle] = deepcopy(valeur)

        # ==================================================
        # 4. VERIFICATION DES UTILISATEURS
        # ==================================================

        for nom in utilisateurs_ha:

            # Si l'utilisateur n'existe pas dans le JSON
            if nom not in ha["utilisateur"]:

                # Créer l'utilisateur avec son template
                ha["utilisateur"][nom] = deepcopy(
                    TEMPLATE_UTILISATEUR
                )

        # ==================================================
        # 5. VERIFICATION DES PIECES
        # ==================================================

        for area in liste_pieces:

            nom_piece = area["name"]
            id_piece = area["area_id"]

            # Si la pièce n'existe pas dans le JSON
            if nom_piece not in ha["maison"]:

                # Créer la pièce avec son template
                ha["maison"][nom_piece] = deepcopy(
                    TEMPLATE_PIECES
                )

                # Attribuer l'identifiant Home Assistant
                ha["maison"][nom_piece]["id"] = id_piece

        # ==================================================
        # 6. SAUVEGARDE DU JSON
        # ==================================================

        with open(NOM_FICHIER, "w", encoding="utf-8") as fichier:
            json.dump(
                ha,
                fichier,
                indent=4,
                ensure_ascii=False
            )
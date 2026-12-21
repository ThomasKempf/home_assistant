
"""
Ce fichier contient les fonctions permettant de créer,
lire et modifier le fichier principal JSON.

La lecture et l'écriture sont centralisées dans des fonctions
globales protégées par un verrou.

Tous les autres fichiers peuvent importer directement
lire_json et ecrire_json.
"""

import json
import threading

import home_assistant_com as com

from copy import deepcopy


NOM_FICHIER = "home_assistant.json"


# ==================================================
# GESTION GLOBALE DES ACCES AU JSON
# ==================================================

# Verrou global partagé par toutes les fonctions de ce module
_json_lock = threading.RLock()


def lire_json():
    """
    Lit le fichier JSON.

    Si une autre fonction utilise déjà le fichier,
    attend automatiquement que celle-ci ait terminé.

    :return: Contenu complet du JSON.
    """

    with _json_lock:

        with open(NOM_FICHIER, "r", encoding="utf-8") as fichier:
            return json.load(fichier)


def ecrire_json(donnees):
    """
    Écrit le contenu complet du JSON.

    Si une autre fonction utilise déjà le fichier,
    attend automatiquement que celle-ci ait terminé.
    """

    with _json_lock:

        with open(NOM_FICHIER, "w", encoding="utf-8") as fichier:

            json.dump(
                donnees,
                fichier,
                indent=4,
                ensure_ascii=False
            )


def modifier_json(fonction):
    """
    Effectue une opération complète et sécurisée :

    1. Lecture du JSON
    2. Modification des données
    3. Écriture du JSON

    L'ensemble est protégé par le même verrou.

    Évite les pertes de modifications lorsque plusieurs
    fonctions souhaitent modifier le fichier simultanément.
    """

    with _json_lock:

        # Lecture
        with open(NOM_FICHIER, "r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)

        # Modification
        fonction(donnees)

        # Écriture
        with open(NOM_FICHIER, "w", encoding="utf-8") as fichier:

            json.dump(
                donnees,
                fichier,
                indent=4,
                ensure_ascii=False
            )


# ==================================================
# TEMPLATES JSON
# ==================================================

TEMPLATE_UTILISATEUR = {
    "etat": "absent",
    "evenements": {}
}


TEMPLATE_PIECES = {
    "id": None,
    "statue": "dominant",
    "consigne_mini": 7,
    "temperature_actuel": None,
    "date_mesure": None,
    "consigne_python": None,
    "chauffe": False,
    "manuel": False,
    "manuel_fin": None,
    "manuel_consigne": 7
}


TEMPLATE_GLOBAL = {
    "mise_a_jour": "00:00",
    "utilisateur": {},
    "maison": {},
}


# ==================================================
# CLASSE JSON MANAGER
# ==================================================

class JsonManager:

    def __init__(self):

        if not self.check_json():
            self.creation_json()

    # ==================================================
    # VERIFICATION DU JSON
    # ==================================================

    def check_json(self) -> bool:
        """
        Vérifie si le fichier JSON existe et est valide.
        """

        try:
            lire_json()
            return True

        except (FileNotFoundError, ValueError):
            return False

    # ==================================================
    # CREATION DU JSON
    # ==================================================

    def creation_json(self) -> None:
        """
        Crée le fichier JSON avec les valeurs par défaut.

        Récupère les utilisateurs et les pièces depuis
        Home Assistant.
        """

        # Création de la structure de base
        ha = deepcopy(TEMPLATE_GLOBAL)

        # Récupération des utilisateurs
        liste_utilisateur = com.Liste_deroulante("utilisateur")

        for nom in liste_utilisateur.liste_options():

            ha["utilisateur"][nom] = deepcopy(
                TEMPLATE_UTILISATEUR
            )

        # Récupération des pièces
        for area in com.liste_pieces():

            nom_piece = area["name"]

            ha["maison"][nom_piece] = deepcopy(
                TEMPLATE_PIECES
            )

            ha["maison"][nom_piece]["id"] = area["area_id"]

        # Écriture
        ecrire_json(ha)

    # ==================================================
    # LECTURE ETAT UTILISATEUR
    # ==================================================

    def lire_etat_utilisateur(self, utilisateur: str) -> str:
        """
        Lit l'état d'un utilisateur dans le fichier JSON.

        :param utilisateur: Nom de l'utilisateur.
        :return: État de l'utilisateur.
        """

        donnees = lire_json()

        return donnees["utilisateur"][utilisateur]["etat"]

    # ==================================================
    # ECRITURE ETAT UTILISATEUR
    # ==================================================

    def ecrire_etat_utilisateur(self, utilisateur: str, etat: str) -> None:
        """
        Modifie l'état d'un utilisateur dans le fichier JSON.
        """

        def modification(donnees):

            donnees["utilisateur"][utilisateur]["etat"] = etat

        modifier_json(modification)

    # ==================================================
    # MODIFICATION MISE A JOUR
    # ==================================================

    def modifier_mise_a_jour(self, valeur):
        """
        Modifie uniquement la clé 'mise_a_jour'
        dans home_assistant.json.
        """

        def modification(donnees):

            donnees["mise_a_jour"] = valeur

        modifier_json(modification)

    # ==================================================
    # ACTUALISATION DU JSON
    # ==================================================

    def actualiser_json(self):
        """
        Synchronise la structure du JSON avec Home Assistant.

        - Ajoute les clés globales manquantes.
        - Ajoute les utilisateurs manquants.
        - Ajoute les pièces manquantes.
        - Conserve toutes les données existantes.
        """

        # Récupération des données Home Assistant
        liste_utilisateur = com.Liste_deroulante("utilisateur")

        utilisateurs_ha = liste_utilisateur.liste_options()

        liste_pieces = com.liste_pieces()

        # Modification sécurisée
        def modification(ha):

            # ==========================================
            # 1. CLES GLOBALES
            # ==========================================

            for cle, valeur in TEMPLATE_GLOBAL.items():

                if cle not in ha:
                    ha[cle] = deepcopy(valeur)

            # ==========================================
            # 2. UTILISATEURS
            # ==========================================

            for nom in utilisateurs_ha:

                if nom not in ha["utilisateur"]:

                    ha["utilisateur"][nom] = deepcopy(
                        TEMPLATE_UTILISATEUR
                    )

            # ==========================================
            # 3. PIECES
            # ==========================================

            for area in liste_pieces:

                nom_piece = area["name"]
                id_piece = area["area_id"]

                if nom_piece not in ha["maison"]:

                    ha["maison"][nom_piece] = deepcopy(
                        TEMPLATE_PIECES
                    )

                    ha["maison"][nom_piece]["id"] = id_piece

        modifier_json(modification)

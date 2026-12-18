import netatmo

from .fichiers import charger


# ============================================================
# APPLICATION DES CONSIGNES HOME ASSISTANT
# ============================================================


def envoyer_chauffage_a_HA(fichier="home_assistant.json", afficher:bool=False):
    """
    Applique les consignes de chauffage à toutes les pièces.

    chauffe = True  : consigne_python
    chauffe = False : 7 °C
    """

    donnees = charger(fichier)

    for nom_piece, informations in donnees["maison"].items():

        try:

            chauffe = informations.get("chauffe", False)

            if chauffe is True:

                consigne = informations.get("consigne_python")

                if consigne is None:
                    if afficher: print(f"{nom_piece} : consigne_python indisponible")
                    continue

            else:

                consigne = 7.0

            # Envoi de la consigne à Home Assistant
            netatmo.chauffe_piece(
                nom_piece,
                float(consigne)
            )

            if afficher: print(
                f"{nom_piece} : consigne demandée = {consigne} °C"
            )

        except Exception as erreur:

            if afficher: print(
                f"{nom_piece} : erreur de chauffage - {erreur}"
            )
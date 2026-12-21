import netatmo

from .fichiers import charger


# ============================================================
# VERIFICATION DU CHAUFFAGE DES PIECES DOMINANTES
# ============================================================

def verifier_chauffe_dominant(fichier="home_assistant.json"):

    # Charger les informations de la maison depuis le JSON
    donnees = charger(fichier)

    # Parcourir toutes les pièces de la maison
    for nom, piece in donnees["maison"].items():

        # Ne prendre en compte que les pièces dominantes
        if piece.get("statue") == "dominant":

            # Si une pièce dominante demande du chauffage,
            # arrêter immédiatement la recherche et retourner True
            if piece.get("chauffe") is True:
                return True

    # Aucune pièce dominante ne demande de chauffage
    return False


# ============================================================
# APPLICATION DES CONSIGNES HOME ASSISTANT
# ============================================================

def envoyer_chauffage_a_HA(fichier="home_assistant.json", afficher: bool = True):
    """
    Applique les consignes de chauffage à toutes les pièces.

    Règles :
    - Si aucune pièce dominante ne chauffe :
      les pièces soumises reçoivent une consigne de 7 °C.

    - Si au moins une pièce dominante chauffe :
      les pièces soumises utilisent leur consigne_python.

    - Les pièces dominantes utilisent toujours consigne_python.
    """

    # Charger les informations des pièces depuis le JSON
    donnees = charger(fichier)

    # Vérifier si au moins une pièce dominante demande du chauffage
    # True  : au moins une pièce dominante chauffe
    # False : aucune pièce dominante ne chauffe
    dominant_actif = verifier_chauffe_dominant()

    # Parcourir toutes les pièces de la maison
    ws = netatmo.connexion_home_assistant()
    for nom_piece, informations in donnees["maison"].items():

        try:

            # Récupérer l'état de chauffe de la pièce
            # Cette variable n'est pas utilisée dans la logique actuelle
            chauffe = informations.get("chauffe", False)

            # Récupérer le statut de la pièce
            # Si absent, considérer la pièce comme dominante
            statue = informations.get("statue", "dominant")

            # CAS 1 :
            # La pièce est soumise et aucune pièce dominante ne chauffe
            if statue == "soumis" and dominant_actif == False:

                # Imposer une consigne minimale de 7 °C
                consigne = 7.0

            # CAS 2 :
            # La pièce est dominante OU une pièce dominante chauffe
            else:

                # Utiliser la consigne calculée par Python
                consigne = informations.get("consigne_python")

                # Si aucune consigne n'est disponible,
                # ignorer cette pièce sans envoyer de commande
                if consigne is None:

                    if afficher:
                        print(
                            f"{nom_piece} : consigne_python indisponible"
                        )

                    continue

            # Envoyer la consigne à Home Assistant
            # via le package Netatmo
            print("demande ", nom_piece, consigne)
            netatmo.chauffe_piece(
                nom_piece,
                float(consigne),
                ws = ws
            )
            netatmo.chauffe_piece(
                nom_piece=nom_piece,
                temperature=float(consigne),
                ws=ws
                )
            # Afficher la consigne envoyée si demandé
            if afficher:
                print(
                    f"{nom_piece} : consigne demandée = {consigne} °C"
                )

        # Si une erreur survient pour une pièce,
        # afficher l'erreur et continuer avec les autres pièces
        except Exception as erreur:
            import traceback
            traceback.print_exc()
    ws.close()
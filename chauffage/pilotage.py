import traceback
import netatmo

from .fichiers import charger
from netatmo.home_assistant import commande_ha


# ============================================================
# VERIFICATION DU CHAUFFAGE DES PIECES DOMINANTES
# ============================================================

def verifier_chauffe_dominant(fichier="home_assistant.json"):
    """
    Retourne True si au moins une pièce dominante
    demande du chauffage.
    """

    donnees = charger(fichier)

    for nom, piece in donnees["maison"].items():

        if not isinstance(piece, dict):
            continue

        if piece.get("statue") == "dominant":

            if piece.get("chauffe") is True:
                return True

    return False


# ============================================================
# APPLICATION DES CONSIGNES HOME ASSISTANT
# ============================================================

def envoyer_chauffage_a_HA(
    fichier="home_assistant.json",
    afficher: bool = True
):
    """
    Applique les consignes de chauffage à toutes les pièces.

    Fonctionnement :
    1. Charge les données JSON.
    2. Vérifie si une pièce dominante chauffe.
    3. Ouvre une seule connexion WebSocket.
    4. Récupère tous les états Home Assistant.
    5. Parcourt toutes les pièces.
    6. Calcule la consigne à envoyer.
    7. Envoie uniquement les modifications nécessaires.
    8. Ferme la connexion WebSocket.

    Règles :
    - Pièce dominante : utilise consigne_python.
    - Pièce soumise sans dominante active : 7 °C.
    - Pièce soumise avec dominante active : consigne_python.
    """

    # ==================================================
    # 1. CHARGEMENT DES DONNEES
    # ==================================================

    donnees = charger(fichier)

    # Vérifier directement dans les données déjà chargées
    # si au moins une pièce dominante chauffe.
    dominant_actif = any(
        isinstance(piece, dict)
        and piece.get("statue") == "dominant"
        and piece.get("chauffe") is True
        for piece in donnees["maison"].values()
    )

    if afficher:
        print("\n====================================")
        print("ENVOI DES CONSIGNES HOME ASSISTANT")
        print("====================================")
        print(f"Dominante active : {dominant_actif}")

    # ==================================================
    # 2. CONNEXION UNIQUE HOME ASSISTANT
    # ==================================================

    if afficher:
        print("Ouverture connexion WebSocket...", flush=True)

    ws = netatmo.connexion_home_assistant()

    try:

        if afficher:
            print("Connexion ouverte.", flush=True)
            print("Récupération des états HA...", flush=True)

        # Une seule requête pour récupérer tous les états.
        etats = commande_ha(
            ws,
            1,
            {"type": "get_states"}
        )

        if afficher:
            print(
                f"{len(etats)} états récupérés.",
                flush=True
            )

        # Identifiant de la prochaine commande WebSocket.
        # La commande get_states a utilisé l'identifiant 1.
        prochain_id = 2

        # ==================================================
        # 3. PARCOURS DES PIECES
        # ==================================================

        for nom_piece, informations in donnees["maison"].items():

            try:

                if not isinstance(informations, dict):
                    continue

                # Récupérer le statut de la pièce.
                statue = informations.get(
                    "statue",
                    "dominant"
                )
                manuel = informations.get(
                                    "manuel",
                                    False
                                )

                # ==================================================
                # 4. CALCUL DE LA CONSIGNE
                # ==================================================

                if statue == "soumis" and not dominant_actif and not manuel:

                    consigne = 7.0

                else:

                    consigne = informations.get(
                        "consigne_python"
                    )

                    if consigne is None:

                        if afficher:
                            print(
                                f"{nom_piece} : "
                                "consigne_python indisponible"
                            )

                        continue

                consigne = float(consigne)

                if afficher:
                    print(
                        f"\nDemande : {nom_piece} "
                        f"-> {consigne} °C",
                        flush=True
                    )

                # ==================================================
                # 5. APPLICATION DE LA CONSIGNE
                # ==================================================

                # Utiliser la connexion et les états existants.
                # La fonction retourne True si une commande
                # a été envoyée, False sinon.
                modification = netatmo.chauffe_piece(
                    nom_piece=nom_piece,
                    temperature=consigne,
                    ws=ws,
                    etats=etats,
                    commande_id=prochain_id,
                    afficher=afficher
                )

                # Réserver un identifiant différent pour
                # chaque pièce, même si aucune commande
                # n'a finalement été envoyée.
                prochain_id += 1

                if afficher:

                    if modification:
                        print(
                            f"{nom_piece} : commande envoyée.",
                            flush=True
                        )

                    else:
                        print(
                            f"{nom_piece} : aucune modification.",
                            flush=True
                        )

            except Exception:

                traceback.print_exc()

                # Ne pas interrompre les autres pièces.
                # Réserver également un nouvel identifiant
                # en cas d'erreur pendant le traitement.
                prochain_id += 1

    # ==================================================
    # 6. FERMETURE DE LA CONNEXION
    # ==================================================

    finally:

        if afficher:
            print(
                "\nFermeture connexion WebSocket...",
                flush=True
            )

        ws.close()

        if afficher:
            print("Fin de l'envoi des consignes.", flush=True)
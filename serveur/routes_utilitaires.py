import re
import hashlib
from json_management import lire_json
from datetime import datetime


class RoutesUtilitaires:

    # ------------------------------------------------------
    # VÉRIFICATION DES JOURS
    # ------------------------------------------------------

    def _evenement_programme_ce_jour(self, jours, jour):

        """
        Index :
            Lundi    = 0
            Mardi    = 1
            Mercredi = 2
            Jeudi    = 3
            Vendredi = 4
            Samedi   = 5
            Dimanche = 6
        """

        if not isinstance(jours, (list, tuple)):
            return False

        if len(jours) != 7:
            return False

        try:
            valeur = jours[jour]

        except (IndexError, TypeError):
            return False

        if isinstance(valeur, str):

            valeur = valeur.strip().lower()

            return valeur in ("1", "true", "oui", "yes")

        return valeur is True or valeur == 1

    # ------------------------------------------------------
    # CONVERSION DES ÉVÉNEMENTS
    # ------------------------------------------------------

    def _evenements_en_dictionnaire(self, valeur):

        if isinstance(valeur, list):

            resultat = {}

            for index, evenement in enumerate(valeur):

                if not isinstance(evenement, dict):
                    continue

                nom = str(
                    evenement.get("nom")
                    or f"evenement_{index + 1}"
                )

                cle = nom
                compteur = 2

                while cle in resultat:

                    cle = f"{nom}_{compteur}"
                    compteur += 1

                resultat[cle] = evenement

            return resultat

        if isinstance(valeur, dict):
            return valeur

        return {}

    # ------------------------------------------------------
    # COULEUR STABLE D'UN ÉVÉNEMENT
    # ------------------------------------------------------

    def _couleur_evenement(self, identifiant):

        couleurs = [
            "#6484C2",
            "#D99A45",
            "#69A58A",
            "#A17DBB",
            "#D16F75",
            "#42A6B8",
            "#B18B62",
            "#7E9B62",
            "#C477A5",
            "#7389A0"
        ]

        empreinte = hashlib.sha256(
            identifiant.encode("utf-8")
        ).hexdigest()

        index = int(empreinte[:8], 16) % len(couleurs)

        return couleurs[index]

    # ------------------------------------------------------
    # VALIDATION DES ÉVÉNEMENTS
    # ------------------------------------------------------

    def _valider_evenement(self, donnees):

        utilisateur = str(
            donnees.get("utilisateur", "")
        ).strip()

        etat = donnees.get("etat")

        nom = str(
            donnees.get("nom", "")
        ).strip()

        debut = str(
            donnees.get("debut", "")
        ).strip()

        fin = str(
            donnees.get("fin", "")
        ).strip()

        pieces = donnees.get("pieces")

        if not utilisateur:
            return "Veuillez sélectionner un utilisateur."

        if etat not in ("present", "travail"):
            return "État invalide."

        if not nom:
            return "Le nom de l'événement est obligatoire."

        if len(nom) > 80:
            return "Le nom de l'événement est trop long."

        if (
            not re.fullmatch(r"\d{2}:\d{2}", debut)
            or not re.fullmatch(r"\d{2}:\d{2}", fin)
        ):

            return "Les horaires doivent être au format HH:MM."

        try:

            heure_debut = datetime.strptime(debut, "%H:%M")
            heure_fin = datetime.strptime(fin, "%H:%M")

        except ValueError:
            return "Horaire invalide."

        if heure_debut == heure_fin:
            return "L'heure de début et l'heure de fin doivent être différentes."

        if not isinstance(pieces, dict) or not pieces:
            return "Sélectionnez au moins une pièce."

        with self.verrou_json:
            data = lire_json()

        if utilisateur not in data["utilisateur"]:
            return "Utilisateur inconnu."

        ids_pieces = {
            str(piece.get("id"))
            for piece in data["maison"].values()
            if isinstance(piece, dict) and piece.get("id")
        }

        for identifiant, temperature in pieces.items():

            if str(identifiant) not in ids_pieces:
                return f"Pièce inconnue : {identifiant}."

            try:
                valeur = float(temperature)

            except (TypeError, ValueError):
                return f"Température invalide pour {identifiant}."

            if not 5 <= valeur <= 30:

                return (
                    f"La température de {identifiant} "
                    "doit être comprise entre 5 et 30 °C."
                )

        if etat == "travail":

            jours = donnees.get("jour")

            if (
                not isinstance(jours, list)
                or len(jours) != 7
                or any(valeur not in (0, 1, False, True) for valeur in jours)
                or not any(jours)
            ):

                return (
                    "Sélectionnez au moins un jour "
                    "pour le mode Travail."
                )

        return None

    # ------------------------------------------------------
    # CONSTRUCTION D'UN ÉVÉNEMENT
    # ------------------------------------------------------

    def _construire_evenement(self, donnees):

        etat = donnees["etat"]

        jours = (
            donnees.get("jour")
            if etat == "travail"
            else [1, 1, 1, 1, 1, 1, 1]
        )

        return {
            "nom": donnees["nom"].strip(),

            "jour": [
                1 if valeur else 0
                for valeur in jours
            ],

            "debut": donnees["debut"],
            "fin": donnees["fin"],

            "pieces": {
                str(identifiant): float(temperature)
                for identifiant, temperature in donnees["pieces"].items()
            }
        }
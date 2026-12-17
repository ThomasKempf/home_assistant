import re
from datetime import datetime

from flask import jsonify, render_template, request


class GestionRoutes:

    JOURS = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")

    def _configurer_routes(self):

        @self.app.get("/test")
        def test():
            return "FLASK ACCESSIBLE - OK"

        @self.app.get("/")
        def accueil():
            return render_template("programme.html")

        @self.app.get("/api/config")
        def api_config():
            with self.verrou_json:
                data = self.charger_maison()

            utilisateurs = list(data["utilisateur"].keys())
            pieces = []
            for nom, piece in data["maison"].items():
                if isinstance(piece, dict) and piece.get("id"):
                    pieces.append({"nom": nom, "id": str(piece["id"])})

            return jsonify({"utilisateurs": utilisateurs, "pieces": pieces})

        @self.app.get("/api/evenements")
        def api_liste_evenements():
            utilisateur = request.args.get("utilisateur", "")
            etat = request.args.get("etat", "")
            jour_texte = request.args.get("jour", "0")

            if etat not in ("present", "travail"):
                return jsonify({"success": False, "message": "État invalide."}), 400

            try:
                jour = int(jour_texte)
                if jour < 0 or jour > 6:
                    raise ValueError
            except ValueError:
                return jsonify({"success": False, "message": "Jour invalide."}), 400

            with self.verrou_json:
                data = self.charger_maison()
                personne = data["utilisateur"].get(utilisateur)

            if personne is None:
                return jsonify({"success": False, "message": "Utilisateur inconnu."}), 404

            evenements = self._evenements_en_dictionnaire(
                personne.get("evenements", {})
            )
            evenements_etat = self._evenements_en_dictionnaire(
                evenements.get(etat, {})
            )
            liste = []

            for nom, evenement in evenements_etat.items():
                if not isinstance(evenement, dict):
                    continue

                jours = evenement.get("jour", [1, 1, 1, 1, 1, 1, 1])
                if etat == "travail":
                    if not isinstance(jours, list) or len(jours) != 7:
                        continue
                    if jours[jour] != 1:
                        continue

                element = dict(evenement)
                element["nom"] = element.get("nom") or nom
                element["cle"] = nom
                liste.append(element)

            liste.sort(key=lambda element: element.get("debut", "99:99"))
            return jsonify({"success": True, "evenements": liste})

        @self.app.post("/api/evenements")
        def api_creer_evenement():
            donnees = request.get_json(silent=True) or {}
            erreur = self._valider_evenement(donnees)
            if erreur:
                return jsonify({"success": False, "message": erreur}), 400

            utilisateur = donnees["utilisateur"]
            etat = donnees["etat"]
            nom = donnees["nom"].strip()

            with self.verrou_json:
                data = self.charger_maison()
                personne = data["utilisateur"].get(utilisateur)
                if personne is None:
                    return jsonify({"success": False, "message": "Utilisateur inconnu."}), 404

                racine = self._evenements_en_dictionnaire(
                    personne.get("evenements", {})
                )
                evenements_etat = self._evenements_en_dictionnaire(
                    racine.get(etat, {})
                )
                racine[etat] = evenements_etat
                if nom in evenements_etat:
                    return jsonify({"success": False, "message": "Un événement porte déjà ce nom."}), 409

                evenements_etat[nom] = self._construire_evenement(donnees)
                personne["evenements"] = racine
                self.sauvegarder_maison(data)

            return jsonify({"success": True, "message": "Événement enregistré."})

        @self.app.put("/api/evenements")
        def api_modifier_evenement():
            donnees = request.get_json(silent=True) or {}
            erreur = self._valider_evenement(donnees)
            if erreur:
                return jsonify({"success": False, "message": erreur}), 400

            ancien_nom = str(donnees.get("ancien_nom", "")).strip()
            if not ancien_nom:
                return jsonify({"success": False, "message": "Nom d'origine manquant."}), 400

            utilisateur = donnees["utilisateur"]
            etat = donnees["etat"]
            nouveau_nom = donnees["nom"].strip()

            with self.verrou_json:
                data = self.charger_maison()
                personne = data["utilisateur"].get(utilisateur)
                if personne is None:
                    return jsonify({"success": False, "message": "Utilisateur inconnu."}), 404

                racine = self._evenements_en_dictionnaire(
                    personne.get("evenements", {})
                )
                evenements_etat = self._evenements_en_dictionnaire(
                    racine.get(etat, {})
                )
                racine[etat] = evenements_etat

                if ancien_nom not in evenements_etat:
                    return jsonify({"success": False, "message": "Événement introuvable."}), 404
                if nouveau_nom != ancien_nom and nouveau_nom in evenements_etat:
                    return jsonify({"success": False, "message": "Un événement porte déjà ce nom."}), 409

                evenement = self._construire_evenement(donnees)
                if nouveau_nom != ancien_nom:
                    del evenements_etat[ancien_nom]
                evenements_etat[nouveau_nom] = evenement

                personne["evenements"] = racine
                self.sauvegarder_maison(data)

            return jsonify({"success": True, "message": "Événement modifié."})

        @self.app.delete("/api/evenements")
        def api_supprimer_evenement():
            donnees = request.get_json(silent=True) or {}
            utilisateur = str(donnees.get("utilisateur", ""))
            etat = str(donnees.get("etat", ""))
            nom = str(donnees.get("nom", "")).strip()

            if etat not in ("present", "travail") or not utilisateur or not nom:
                return jsonify({"success": False, "message": "Informations de suppression invalides."}), 400

            with self.verrou_json:
                data = self.charger_maison()
                personne = data["utilisateur"].get(utilisateur)
                if personne is None:
                    return jsonify({"success": False, "message": "Utilisateur inconnu."}), 404

                racine = self._evenements_en_dictionnaire(
                    personne.get("evenements", {})
                )
                evenements_etat = self._evenements_en_dictionnaire(
                    racine.get(etat, {})
                )
                racine[etat] = evenements_etat
                if nom not in evenements_etat:
                    return jsonify({"success": False, "message": "Événement introuvable."}), 404

                del evenements_etat[nom]
                personne["evenements"] = racine
                self.sauvegarder_maison(data)

            return jsonify({"success": True, "message": "Événement supprimé."})

    def _evenements_en_dictionnaire(self, valeur):
        # Accepte les anciennes valeurs [] et les listes d'événements.
        if isinstance(valeur, list):
            resultat = {}
            for index, evenement in enumerate(valeur):
                if not isinstance(evenement, dict):
                    continue
                nom = str(evenement.get("nom") or f"evenement_{index + 1}")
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

    def _valider_evenement(self, donnees):
        utilisateur = str(donnees.get("utilisateur", "")).strip()
        etat = donnees.get("etat")
        nom = str(donnees.get("nom", "")).strip()
        debut = str(donnees.get("debut", "")).strip()
        fin = str(donnees.get("fin", "")).strip()
        pieces = donnees.get("pieces")

        if not utilisateur:
            return "Veuillez sélectionner un utilisateur."
        if etat not in ("present", "travail"):
            return "État invalide."
        if not nom:
            return "Le nom de l'événement est obligatoire."
        if len(nom) > 80:
            return "Le nom de l'événement est trop long."
        if not re.fullmatch(r"\d{2}:\d{2}", debut) or not re.fullmatch(r"\d{2}:\d{2}", fin):
            return "Les horaires doivent être au format HH:MM."
        try:
            heure_debut = datetime.strptime(debut, "%H:%M")
            heure_fin = datetime.strptime(fin, "%H:%M")
        except ValueError:
            return "Horaire invalide."
        if heure_debut >= heure_fin:
            return "L'heure de fin doit être après l'heure de début."
        if not isinstance(pieces, dict) or not pieces:
            return "Sélectionnez au moins une pièce."

        with self.verrou_json:
            data = self.charger_maison()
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
                return f"La température de {identifiant} doit être comprise entre 5 et 30 °C."

        if etat == "travail":
            jours = donnees.get("jour")
            if (
                not isinstance(jours, list)
                or len(jours) != 7
                or any(valeur not in (0, 1, False, True) for valeur in jours)
                or not any(jours)
            ):
                return "Sélectionnez au moins un jour pour le mode Travail."

        return None

    def _construire_evenement(self, donnees):
        etat = donnees["etat"]
        jours = donnees.get("jour") if etat == "travail" else [1, 1, 1, 1, 1, 1, 1]

        return {
            "nom": donnees["nom"].strip(),
            "jour": [1 if valeur else 0 for valeur in jours],
            "debut": donnees["debut"],
            "fin": donnees["fin"],
            "pieces": {
                str(identifiant): float(temperature)
                for identifiant, temperature in donnees["pieces"].items()
            }
        }

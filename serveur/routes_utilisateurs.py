
from flask import jsonify, request
from json_management import lire_json, ecrire_json


class RoutesUtilisateurs:

    def _configurer_routes_utilisateurs(self):

        # --------------------------------------------------
        # LISTE DES UTILISATEURS
        # --------------------------------------------------

        @self.app.get("/api/utilisateurs")
        def api_liste_utilisateurs():

            with self.verrou_json:
                data = lire_json()

            utilisateurs = []

            for nom, personne in data["utilisateur"].items():

                if not isinstance(personne, dict):
                    continue

                utilisateurs.append({
                    "nom": nom,
                    "etat": personne.get("etat", "absent")
                })

            return jsonify({
                "success": True,
                "utilisateurs": utilisateurs
            })

        # --------------------------------------------------
        # MODIFICATION DE L'ÉTAT
        # --------------------------------------------------

        @self.app.put("/api/utilisateurs")
        def api_modifier_utilisateur():

            donnees = request.get_json(silent=True) or {}

            nom = donnees.get("nom")
            etat = donnees.get("etat")

            if not isinstance(nom, str) or not nom.strip():
                return jsonify({
                    "success": False,
                    "message": "Nom d'utilisateur invalide."
                }), 400

            if etat not in ("present", "travail", "absent"):
                return jsonify({
                    "success": False,
                    "message": "État invalide."
                }), 400

            with self.verrou_json:

                data = lire_json()

                personne = data["utilisateur"].get(nom)

                if not isinstance(personne, dict):
                    return jsonify({
                        "success": False,
                        "message": "Utilisateur introuvable."
                    }), 404

                personne["etat"] = etat

                ecrire_json(data)

            self.actualiser_planning()

            return jsonify({
                "success": True,
                "message": "État de l'utilisateur enregistré."
            })

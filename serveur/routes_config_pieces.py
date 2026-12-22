from flask import jsonify, request
from json_management import lire_json, ecrire_json

class RoutesConfigPieces:

    def _configurer_routes_config_pieces(self):

        @self.app.get("/api/config_pieces")
        def lire_config_pieces():

            with self.verrou_json:
                data = lire_json()

            pieces = []

            for nom, informations in data["maison"].items():

                if not isinstance(informations, dict):
                    continue

                pieces.append({
                    "nom": nom,
                    "statut": informations.get("statue", "soumis"),
                    "consigne_mini": informations.get("consigne_mini", 7)
                })

            return jsonify({
                "success": True,
                "pieces": pieces
            })

        @self.app.put("/api/config_pieces")
        def modifier_config_pieces():

            donnees = request.get_json(silent=True) or {}

            nom = donnees.get("nom")
            statut = donnees.get("statut")

            if statut not in ("dominant", "soumis"):
                return jsonify({
                    "success": False,
                    "message": "Statut invalide."
                }), 400

            try:
                consigne = float(donnees.get("consigne_mini"))

                if not 5 <= consigne <= 30:
                    raise ValueError

            except (ValueError, TypeError):
                return jsonify({
                    "success": False,
                    "message": "La consigne doit être comprise entre 5 et 30 °C."
                }), 400

            with self.verrou_json:

                data = lire_json()

                if nom not in data["maison"]:
                    return jsonify({
                        "success": False,
                        "message": "Pièce introuvable."
                    }), 404

                piece = data["maison"][nom]

                piece["statue"] = statut
                piece["consigne_mini"] = consigne

                ecrire_json(data)

            self.actualiser_planning()

            return jsonify({
                "success": True,
                "message": "Configuration enregistrée."
            })
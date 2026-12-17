from flask import jsonify


class RoutesConfig:

    def _configurer_routes_config(self):

        @self.app.get("/api/config")
        def api_config():

            with self.verrou_json:
                data = self.charger_maison()

            utilisateurs = list(data["utilisateur"].keys())
            pieces = []

            for nom, piece in data["maison"].items():

                if isinstance(piece, dict) and piece.get("id"):

                    pieces.append({
                        "nom": nom,
                        "id": str(piece["id"])
                    })

            return jsonify({
                "utilisateurs": utilisateurs,
                "pieces": pieces
            })
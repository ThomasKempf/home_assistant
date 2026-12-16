from flask import render_template, request, jsonify


class GestionRoutes:

    def _configurer_routes(self):

        @self.app.route("/test")
        def test():
            return "Serveur Flask opérationnel"

        @self.app.route("/")
        def accueil():
            return render_template("programme.html")
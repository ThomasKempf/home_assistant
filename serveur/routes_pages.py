from flask import render_template


class RoutesPages:

    def _configurer_routes_pages(self):

        @self.app.get("/test")
        def test():
            return "FLASK ACCESSIBLE - OK"

        @self.app.get("/")
        def accueil():
            return render_template("programme.html")

        @self.app.get("/maison")
        def maison():
            return render_template("maison.html")

        @self.app.get("/config_pieces")
        def config_pieces():
            return render_template("config_pieces.html")

        @self.app.get("/manuel")
        def manuel():
            return render_template("manuel.html")

        @self.app.get("/utilisateurs")
        def utilisateurs():
            return render_template("utilisateurs.html")
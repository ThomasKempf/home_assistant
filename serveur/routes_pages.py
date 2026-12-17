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
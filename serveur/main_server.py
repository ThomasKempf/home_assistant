
from flask import Flask
from pathlib import Path

from .fichiers import GestionFichiers
from .generation_html import GenerationHTML
from .routes import GestionRoutes


class Serveur(
    GestionFichiers,
    GenerationHTML,
    GestionRoutes
):

    def __init__(self):

        self.app = Flask(__name__)

        # ==================================================
        # CHEMINS DES FICHIERS
        # ==================================================

        self.dossier_application = Path(__file__).parent

        self.dossier_templates = (
            self.dossier_application / "templates"
        )

        self.fichier_html = (
            self.dossier_templates / "programme.html"
        )

        self.fichier_maison = (
            self.dossier_application / "home_assistant.json"
        )

        self.fichier_programme = (
            self.dossier_application / "programme.json"
        )

        # ==================================================
        # INITIALISATION
        # ==================================================

        self.verifier_fichiers()

        self._generer_html()
        self._configurer_routes()

    # ==================================================
    # DEMARRAGE
    # ==================================================

    def demarrer(self):

        print("====================================")
        print("SERVEUR FLASK")
        print("====================================")
        print("Adresse locale : http://127.0.0.1:5000")
        print("Test           : http://127.0.0.1:5000/test")
        print("====================================")

        self.app.run(
            host="127.0.0.1",
            port=5000,
            debug=False,
            use_reloader=False,
            threaded=True
        )

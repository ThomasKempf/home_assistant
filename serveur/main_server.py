from pathlib import Path
from threading import RLock

from flask import Flask

from .fichiers import GestionFichiers
from .routes import GestionRoutes


class Serveur(GestionFichiers, GestionRoutes):

    def __init__(self):
        self.dossier_application = Path(__file__).resolve().parent
        self.dossier_projet = self.dossier_application.parent
        self.dossier_templates = self.dossier_application / "templates"

        # Les fichiers JSON sont à la racine, au même niveau que main.py.
        self.fichier_maison = self.dossier_projet / "home_assistant.json"
        self.fichier_programme = self.dossier_projet / "programme.json"

        self.verrou_json = RLock()

        self.app = Flask(
            __name__,
            template_folder=str(self.dossier_templates)
        )
        print("Dossier application :", self.dossier_application)
        print("Dossier projet :", self.dossier_projet)
        print("Fichier JSON :", self.fichier_maison)
        print("JSON existe :", self.fichier_maison.exists())
        self.verifier_fichiers()
        self._configurer_routes()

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

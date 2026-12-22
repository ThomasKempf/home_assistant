
from pathlib import Path
from threading import RLock, Lock
from queue import Queue
import logging
from flask import Flask

from .fichiers import GestionFichiers
from .routes import GestionRoutes


class Serveur(GestionFichiers, GestionRoutes):

    def __init__(self, mode: str):
        self.dossier_application = Path(__file__).resolve().parent
        self.dossier_projet = self.dossier_application.parent
        self.dossier_templates = self.dossier_application / "templates"
        self.fichier_maison = self.dossier_projet / "home_assistant.json"
        self.modification_manuelle = False

        self.verrou_json = RLock()

        # Gestion des navigateurs connectés en SSE.
        self.clients_sse = set()
        self.verrou_sse = Lock()

        self.app = Flask(
            __name__,
            template_folder=str(self.dossier_templates)
        )

        self.app.config["MODE"] = mode

        self.verifier_fichiers()
        self._configurer_routes()

    def actualiser_planning(self):
        """
        Signale aux pages maison ouvertes qu'une modification
        du planning est disponible.
        """

        with self.verrou_sse:
            for client in list(self.clients_sse):
                client.put("actualiser")


    def actualiser_page_manuel(self):
        """
        Demande aux navigateurs ouverts d'actualiser la page manuel.
        """
        print("acutaliser_page_manuel")
        with self.verrou_sse:
            for client in list(self.clients_sse):
                client.put("actualiser_manuel")

    def actualiser_pages(self, exception=None):
        """
        Demande à tous les navigateurs connectés
        d'actualiser la page actuellement affichée,
        sauf celles présentes dans exception.
        """
        if exception is None:
            exception = []

        with self.verrou_sse:
            for client in list(self.clients_sse):
                if client not in exception:
                    client.put("actualiser_pages")

    def demarrer(self):
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        print("====================================")
        print("SERVEUR FLASK")
        print("====================================")
        print("Adresse locale : http://127.0.0.1:5000")
        print("Test           : http://127.0.0.1:5000/test")
        print("Test           : http://127.0.0.1:5000/maison")
        print("Test           : http://127.0.0.1:5000/config_pieces")
        print("Test           : http://127.0.0.1:5000/manuel")
        print("Test           : http://127.0.0.1:5000/utilisateurs")
        print("====================================")

        self.app.run(
            host="127.0.0.1",
            port=5000,
            debug=False,
            use_reloader=False,
            threaded=True
        )
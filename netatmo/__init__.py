"""Interface publique du paquet Netatmo."""
from .config import configurer
from .pieces import liste_pieces, temperature_piece
from .correspondance import initialise_correspondance_pieces as _initialise
from .temperatures import lire_temperature
from .home_assistant import connexion_home_assistant as _connexion_home_assistant, commande_ha, liste_appareils as _appareils
from .chauffage import chauffe_piece as _chauffe, liste_climats as _climats, verifier_consigne as _verifier, trouver_climate as _trouver
from .chauffage import initialiser_correspondance_climate as _initialiser_climate
from .api import test_homestatus
from . import config

HA_URL = ''
TOKEN = ''

def _synchroniser():
    config.HA_URL = HA_URL or config.HA_URL
    config.TOKEN = TOKEN or config.TOKEN

def initialise_correspondance_pieces(fichier='home_assistant.json', afficher=False):
    _synchroniser()
    return _initialise(fichier, afficher=afficher)

def liste_appareils(afficher=False):
    _synchroniser()
    return _appareils(afficher=afficher)

def chauffe_piece(
    nom_piece,
    temperature,
    ws,
    etats,
    commande_id,
    afficher=True
):
    _synchroniser()

    return _chauffe(
        nom_piece=nom_piece,
        consigne=temperature,
        ws=ws,
        etats=etats,
        commande_id=commande_id,
        afficher=afficher
    )


def verifier_consigne(nom_piece, consigne):
    _synchroniser()
    return _verifier(nom_piece, consigne)

def trouver_climate(nom_piece):
    _synchroniser()
    return _trouver(nom_piece)

def liste_climats():
    _synchroniser()
    return _climats()

def initialiser_correspondance_climate():
    _synchroniser()
    return _initialiser_climate()

def connexion_home_assistant():
    _synchroniser()
    return _connexion_home_assistant()
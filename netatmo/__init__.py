"""Interface publique du paquet Netatmo."""
from .config import configurer
from .pieces import liste_pieces, temperature_piece
from .correspondance import initialise_correspondance_pieces
from .temperatures import lire_temperature, actualise_temperature
from .home_assistant import connexion_home_assistant, commande_ha, liste_appareils
from . import config

# Compatibilité avec netatmo.HA_URL = ... et netatmo.TOKEN = ...
HA_URL = ""
TOKEN = ""

def _synchroniser():
    config.HA_URL = HA_URL or config.HA_URL
    config.TOKEN = TOKEN or config.TOKEN

_original_initialise = initialise_correspondance_pieces
_original_actualise = actualise_temperature
_original_liste_appareils = liste_appareils

def initialise_correspondance_pieces(fichier="home_assistant.json"):
    _synchroniser()
    return _original_initialise(fichier)

def actualise_temperature(fichier="home_assistant.json"):
    _synchroniser()
    return _original_actualise(fichier)

def liste_appareils():
    _synchroniser()
    return _original_liste_appareils()

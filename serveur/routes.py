from .routes_pages import RoutesPages
from .routes_config import RoutesConfig
from .routes_planning import RoutesPlanning
from .routes_evenements import RoutesEvenements
from .routes_utilitaires import RoutesUtilitaires
from .routes_config_pieces import RoutesConfigPieces
from .routes_manuel import RoutesManuel
from .routes_utilisateurs import RoutesUtilisateurs

class GestionRoutes(
    RoutesPages,
    RoutesConfig,
    RoutesPlanning,
    RoutesEvenements,
    RoutesUtilitaires,
    RoutesConfigPieces,
    RoutesManuel,
    RoutesUtilisateurs
):

    JOURS = (
        "Lundi",
        "Mardi",
        "Mercredi",
        "Jeudi",
        "Vendredi",
        "Samedi",
        "Dimanche"
    )

    def _configurer_routes(self):

        self._configurer_routes_pages()
        self._configurer_routes_config()
        self._configurer_routes_planning()
        self._configurer_routes_evenements()
        self._configurer_routes_config_pieces()
        self._configurer_routes_manuel()
        self._configurer_routes_utilisateurs()
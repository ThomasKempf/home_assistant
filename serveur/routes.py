from .routes_pages import RoutesPages
from .routes_config import RoutesConfig
from .routes_planning import RoutesPlanning
from .routes_evenements import RoutesEvenements
from .routes_utilitaires import RoutesUtilitaires


class GestionRoutes(
    RoutesPages,
    RoutesConfig,
    RoutesPlanning,
    RoutesEvenements,
    RoutesUtilitaires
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
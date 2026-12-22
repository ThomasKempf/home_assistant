from datetime import datetime
from math import isfinite
from flask import jsonify, request
from json_management import lire_json, ecrire_json


class RoutesManuel:
    def _configurer_routes_manuel(self):
        @self.app.get('/api/manuel')
        def lire_manuel():
            with self.verrou_json:
                data = lire_json()
            pieces = []
            for nom, p in data['maison'].items():
                if not isinstance(p, dict):
                    continue
                pieces.append({
                    'nom': nom,
                    'statue': p.get('statue'),
                    'temperature_actuel': p.get('temperature_actuel'),
                    'consigne_python': p.get('consigne_python'),
                    'consigne_mini': p.get('consigne_mini'),
                    'chauffe': p.get('chauffe') is True,
                    'manuel': p.get('manuel') is True,
                    'manuel_fin': p.get('manuel_fin'),
                    'manuel_consigne': p.get('manuel_consigne', 7),
                })

            return jsonify(success=True, pieces=pieces)

        @self.app.put('/api/manuel')
        def enregistrer_manuel():
            valeurs = request.get_json(silent=True)
            if not isinstance(valeurs, dict):
                return jsonify(success=False, message='Données invalides.'), 400
            nom = valeurs.get('nom')
            try:
                consigne = float(valeurs['manuel_consigne'])
                if not isfinite(consigne) or not 7 <= consigne <= 30 or abs(consigne * 2 - round(consigne * 2)) > 1e-8:
                    raise ValueError
            except (ValueError, TypeError, KeyError):
                return jsonify(success=False, message='Consigne invalide : 7 à 30 °C, par pas de 0,5 °C.'), 400
            try:
                fin = datetime.strptime(valeurs['manuel_fin'], '%Y-%m-%dT%H:%M')
                if fin <= datetime.now():
                    raise ValueError
            except (ValueError, TypeError, KeyError):
                return jsonify(success=False, message='Choisissez une date et une heure futures.'), 400
            with self.verrou_json:
                data = lire_json()
                if not isinstance(nom, str) or nom not in data['maison'] or not isinstance(data['maison'][nom], dict):
                    return jsonify(success=False, message='Pièce introuvable.'), 404
                piece = data['maison'][nom]
                piece['manuel'] = True
                piece['manuel_fin'] = fin.strftime('%Y-%m-%dT%H:%M')
                piece['manuel_consigne'] = consigne
                ecrire_json(data)
            self.actualiser_planning()
            self.modification_manuelle = True
            return jsonify(success=True, message='Commande manuelle enregistrée.')


        @self.app.delete("/api/manuel")
        def supprimer_manuel():

            donnees = request.get_json(silent=True) or {}
            nom = donnees.get("nom")

            with self.verrou_json:

                data = lire_json()

                if nom not in data["maison"]:
                    return jsonify({
                        "success": False,
                        "message": "Pièce introuvable."
                    }), 404

                # Désactiver le mode manuel
                data["maison"][nom]["manuel"] = False

                # Enregistrer le JSON
                ecrire_json(data)

                # Signaler une modification au programme principal
                self.modification_manuelle = True

            # Notifier les navigateurs
            self.actualiser_page_manuel()

            return jsonify({
                "success": True,
                "message": "Mode manuel désactivé."
            })

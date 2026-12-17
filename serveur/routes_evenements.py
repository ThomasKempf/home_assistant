from flask import jsonify, request


class RoutesEvenements:

    def _configurer_routes_evenements(self):

        # --------------------------------------------------
        # LISTE DES ÉVÉNEMENTS
        # --------------------------------------------------

        @self.app.get("/api/evenements")
        def api_liste_evenements():

            utilisateur = request.args.get("utilisateur", "")
            etat = request.args.get("etat", "")
            jour_texte = request.args.get("jour", "0")

            if etat not in ("present", "travail"):

                return jsonify({
                    "success": False,
                    "message": "État invalide."
                }), 400

            try:

                jour = int(jour_texte)

                if jour < 0 or jour > 6:
                    raise ValueError

            except ValueError:

                return jsonify({
                    "success": False,
                    "message": "Jour invalide."
                }), 400

            with self.verrou_json:

                data = self.charger_maison()
                personne = data["utilisateur"].get(utilisateur)

            if personne is None:

                return jsonify({
                    "success": False,
                    "message": "Utilisateur inconnu."
                }), 404

            evenements = self._evenements_en_dictionnaire(
                personne.get("evenements", {})
            )

            evenements_etat = self._evenements_en_dictionnaire(
                evenements.get(etat, {})
            )

            liste = []

            for nom, evenement in evenements_etat.items():

                if not isinstance(evenement, dict):
                    continue

                jours = evenement.get(
                    "jour",
                    [1, 1, 1, 1, 1, 1, 1]
                )

                if etat == "travail":

                    if not self._evenement_programme_ce_jour(
                        jours,
                        jour
                    ):
                        continue

                element = dict(evenement)
                element["nom"] = element.get("nom") or nom
                element["cle"] = nom

                liste.append(element)

            liste.sort(
                key=lambda element: element.get("debut", "99:99")
            )

            return jsonify({
                "success": True,
                "evenements": liste
            })

        # --------------------------------------------------
        # CRÉATION
        # --------------------------------------------------

        @self.app.post("/api/evenements")
        def api_creer_evenement():

            donnees = request.get_json(silent=True) or {}

            erreur = self._valider_evenement(donnees)

            if erreur:

                return jsonify({
                    "success": False,
                    "message": erreur
                }), 400

            utilisateur = donnees["utilisateur"]
            etat = donnees["etat"]
            nom = donnees["nom"].strip()

            with self.verrou_json:

                data = self.charger_maison()
                personne = data["utilisateur"].get(utilisateur)

                if personne is None:

                    return jsonify({
                        "success": False,
                        "message": "Utilisateur inconnu."
                    }), 404

                racine = self._evenements_en_dictionnaire(
                    personne.get("evenements", {})
                )

                evenements_etat = self._evenements_en_dictionnaire(
                    racine.get(etat, {})
                )

                racine[etat] = evenements_etat

                if nom in evenements_etat:

                    return jsonify({
                        "success": False,
                        "message": "Un événement porte déjà ce nom."
                    }), 409

                evenements_etat[nom] = self._construire_evenement(
                    donnees
                )

                personne["evenements"] = racine

                self.sauvegarder_maison(data)

            self.actualiser_planning()

            return jsonify({
                "success": True,
                "message": "Événement enregistré."
            })

        # --------------------------------------------------
        # MODIFICATION
        # --------------------------------------------------

        @self.app.put("/api/evenements")
        def api_modifier_evenement():

            donnees = request.get_json(silent=True) or {}

            erreur = self._valider_evenement(donnees)

            if erreur:

                return jsonify({
                    "success": False,
                    "message": erreur
                }), 400

            ancien_nom = str(
                donnees.get("ancien_nom", "")
            ).strip()

            if not ancien_nom:

                return jsonify({
                    "success": False,
                    "message": "Nom d'origine manquant."
                }), 400

            utilisateur = donnees["utilisateur"]
            etat = donnees["etat"]
            nouveau_nom = donnees["nom"].strip()

            with self.verrou_json:

                data = self.charger_maison()
                personne = data["utilisateur"].get(utilisateur)

                if personne is None:

                    return jsonify({
                        "success": False,
                        "message": "Utilisateur inconnu."
                    }), 404

                racine = self._evenements_en_dictionnaire(
                    personne.get("evenements", {})
                )

                evenements_etat = self._evenements_en_dictionnaire(
                    racine.get(etat, {})
                )

                racine[etat] = evenements_etat

                if ancien_nom not in evenements_etat:

                    return jsonify({
                        "success": False,
                        "message": "Événement introuvable."
                    }), 404

                if (
                    nouveau_nom != ancien_nom
                    and nouveau_nom in evenements_etat
                ):

                    return jsonify({
                        "success": False,
                        "message": "Un événement porte déjà ce nom."
                    }), 409

                evenement = self._construire_evenement(donnees)

                if nouveau_nom != ancien_nom:
                    del evenements_etat[ancien_nom]

                evenements_etat[nouveau_nom] = evenement

                personne["evenements"] = racine

                self.sauvegarder_maison(data)

            self.actualiser_planning()

            return jsonify({
                "success": True,
                "message": "Événement modifié."
            })

        # --------------------------------------------------
        # SUPPRESSION
        # --------------------------------------------------

        @self.app.delete("/api/evenements")
        def api_supprimer_evenement():

            donnees = request.get_json(silent=True) or {}

            utilisateur = str(
                donnees.get("utilisateur", "")
            )

            etat = str(
                donnees.get("etat", "")
            )

            nom = str(
                donnees.get("nom", "")
            ).strip()

            if (
                etat not in ("present", "travail")
                or not utilisateur
                or not nom
            ):

                return jsonify({
                    "success": False,
                    "message": "Informations de suppression invalides."
                }), 400

            with self.verrou_json:

                data = self.charger_maison()
                personne = data["utilisateur"].get(utilisateur)

                if personne is None:

                    return jsonify({
                        "success": False,
                        "message": "Utilisateur inconnu."
                    }), 404

                racine = self._evenements_en_dictionnaire(
                    personne.get("evenements", {})
                )

                evenements_etat = self._evenements_en_dictionnaire(
                    racine.get(etat, {})
                )

                racine[etat] = evenements_etat

                if nom not in evenements_etat:

                    return jsonify({
                        "success": False,
                        "message": "Événement introuvable."
                    }), 404

                del evenements_etat[nom]

                personne["evenements"] = racine

                self.sauvegarder_maison(data)

            self.actualiser_planning()

            return jsonify({
                "success": True,
                "message": "Événement supprimé."
            })
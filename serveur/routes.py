
import re
import hashlib
import json

from queue import Queue, Empty
from datetime import datetime

from flask import (
    jsonify,
    render_template,
    request,
    Response,
    stream_with_context
)


class GestionRoutes:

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

        @self.app.get("/test")
        def test():
            return "FLASK ACCESSIBLE - OK"

        @self.app.get("/")
        def accueil():
            return render_template("programme.html")

        @self.app.route("/maison")
        def maison():
            return render_template("maison.html")

        # --------------------------------------------------
        # NOTIFICATIONS DU PLANNING (SSE)
        # --------------------------------------------------

        @self.app.get("/api/planning/stream")
        def api_planning_stream():

            client = Queue()

            with self.verrou_sse:
                self.clients_sse.add(client)

            def generer():

                try:
                    yield "event: connected\ndata: {}\n\n"

                    while True:
                        try:
                            message = client.get(timeout=15)

                            yield (
                                "event: planning\n"
                                f"data: {json.dumps({'action': message})}\n\n"
                            )

                        except Empty:
                            yield ": keep-alive\n\n"

                finally:
                    with self.verrou_sse:
                        self.clients_sse.discard(client)

            return Response(
                stream_with_context(generer()),
                mimetype="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "X-Accel-Buffering": "no"
                }
            )

        # --------------------------------------------------
        # CONFIGURATION
        # --------------------------------------------------

        @self.app.get("/api/config")
        def api_config():

            with self.verrou_json:
                data = self.charger_maison()

            utilisateurs = list(data["utilisateur"].keys())
            pieces = []

            for nom, piece in data["maison"].items():

                if isinstance(piece, dict) and piece.get("id"):
                    pieces.append({
                        "nom": nom,
                        "id": str(piece["id"])
                    })

            return jsonify({
                "utilisateurs": utilisateurs,
                "pieces": pieces
            })

        # --------------------------------------------------
        # PLANNING GLOBAL DU CHAUFFAGE
        # --------------------------------------------------

        @self.app.get("/api/planning")
        def api_planning():

            jour = request.args.get("jour")

            try:
                jour = (
                    datetime.now().weekday()
                    if jour is None
                    else int(jour)
                )

                if jour < 0 or jour > 6:
                    raise ValueError

            except ValueError:
                return jsonify({
                    "success": False,
                    "message": "Jour invalide."
                }), 400

            with self.verrou_json:
                data = self.charger_maison()

            planning = {}

            # Associer chaque identifiant de pièce à son nom.
            noms_pieces = {}

            for nom, piece in data["maison"].items():

                if isinstance(piece, dict) and piece.get("id"):
                    noms_pieces[str(piece["id"])] = nom

            # --------------------------------------------------
            # RÉCUPÉRATION DES ÉVÉNEMENTS
            # --------------------------------------------------

            for utilisateur, personne in data["utilisateur"].items():

                if not isinstance(personne, dict):
                    continue

                # Récupérer l'état actuel de la personne.
                etat_actuel = personne.get("etat")

                # Seuls les états présent et travail sont utilisés.
                # Un utilisateur absent ne participe pas au planning.
                if etat_actuel not in ("present", "travail"):
                    continue

                racine = self._evenements_en_dictionnaire(
                    personne.get("evenements", {})
                )

                # Récupérer uniquement les événements de l'état actuel.
                evenements = self._evenements_en_dictionnaire(
                    racine.get(etat_actuel, {})
                )

                for cle, evenement in evenements.items():

                    if not isinstance(evenement, dict):
                        continue

                    # ------------------------------------------
                    # FILTRAGE DES JOURS
                    # ------------------------------------------

                    # Les événements PRESENT sont valables tous les jours.
                    #
                    # Les événements TRAVAIL ne sont retenus que
                    # si le jour sélectionné est coché dans leur planning.

                    if etat_actuel == "travail":

                        jours = evenement.get("jour", [])

                        if not self._evenement_programme_ce_jour(
                            jours,
                            jour
                        ):
                            continue

                    # ------------------------------------------
                    # HORAIRES
                    # ------------------------------------------

                    debut = evenement.get("debut", "")
                    fin = evenement.get("fin", "")

                    try:
                        heure_debut = datetime.strptime(
                            debut,
                            "%H:%M"
                        )

                        heure_fin = datetime.strptime(
                            fin,
                            "%H:%M"
                        )

                        debut_minutes = (
                            heure_debut.hour * 60
                            + heure_debut.minute
                        )

                        fin_minutes = (
                            heure_fin.hour * 60
                            + heure_fin.minute
                        )

                    except (ValueError, TypeError):
                        continue

                    if debut_minutes >= fin_minutes:
                        continue

                    pieces = evenement.get("pieces", {})

                    if not isinstance(pieces, dict):
                        continue

                    # Identifiant stable de l'événement.
                    identifiant = (
                        f"{utilisateur}|{etat_actuel}|{cle}"
                    )

                    couleur = self._couleur_evenement(
                        identifiant
                    )

                    for id_piece, temperature in pieces.items():

                        id_piece = str(id_piece)

                        if id_piece not in noms_pieces:
                            continue

                        try:
                            temperature = float(temperature)

                        except (ValueError, TypeError):
                            continue

                        if not 5 <= temperature <= 30:
                            continue

                        evenement_piece = {
                            "identifiant": identifiant,
                            "nom": str(
                                evenement.get("nom") or cle
                            ),
                            "utilisateur": utilisateur,
                            "etat": etat_actuel,
                            "debut": debut,
                            "fin": fin,
                            "debut_minutes": debut_minutes,
                            "fin_minutes": fin_minutes,
                            "temperature": temperature,
                            "couleur": couleur
                        }

                        planning.setdefault(
                            id_piece,
                            []
                        ).append(evenement_piece)

            # --------------------------------------------------
            # CALCUL DES SEGMENTS PAR PIÈCE
            # --------------------------------------------------

            resultat = []

            for id_piece, nom_piece in noms_pieces.items():

                piece = data["maison"][nom_piece]

                evenements = planning.get(id_piece, [])

                evenements.sort(
                    key=lambda e: (
                        e["debut_minutes"],
                        e["fin_minutes"],
                        e["utilisateur"],
                        e["identifiant"]
                    )
                )

                limites = {0, 1440}

                for evenement in evenements:
                    limites.add(evenement["debut_minutes"])
                    limites.add(evenement["fin_minutes"])

                limites = sorted(limites)

                segments = []

                for index in range(len(limites) - 1):

                    debut = limites[index]
                    fin = limites[index + 1]

                    actifs = [
                        e for e in evenements
                        if e["debut_minutes"] <= debut
                        and e["fin_minutes"] >= fin
                    ]

                    # ------------------------------------------
                    # PÉRIODE ACTIVE
                    # ------------------------------------------

                    if actifs:

                        # Retenir la température la plus élevée.
                        # En cas d'égalité, choix déterministe.
                        gagnant = max(
                            actifs,
                            key=lambda e: (
                                e["temperature"],
                                e["identifiant"]
                            )
                        )

                        segment = {
                            "debut": debut,
                            "fin": fin,
                            "temperature": gagnant["temperature"],
                            "couleur": gagnant["couleur"],
                            "identifiant": gagnant["identifiant"],
                            "nom": gagnant["nom"],
                            "utilisateur": gagnant["utilisateur"],
                            "etat": gagnant["etat"]
                        }

                    # ------------------------------------------
                    # PÉRIODE INACTIVE
                    # ------------------------------------------

                    else:

                        try:
                            temperature_mini = float(
                                piece.get("consigne_mini", 12)
                            )

                        except (ValueError, TypeError):
                            temperature_mini = 12.0

                        segment = {
                            "debut": debut,
                            "fin": fin,
                            "temperature": temperature_mini,
                            "couleur": "#808080",
                            "identifiant": "temperature_mini",
                            "nom": "Température minimale",
                            "utilisateur": "",
                            "etat": "inactif"
                        }

                    # ------------------------------------------
                    # FUSION DES SEGMENTS CONSÉCUTIFS
                    # ------------------------------------------

                    if (
                        segments
                        and segments[-1]["identifiant"] == segment["identifiant"]
                        and segments[-1]["temperature"] == segment["temperature"]
                        and segments[-1]["fin"] == segment["debut"]
                    ):
                        segments[-1]["fin"] = segment["fin"]

                    else:
                        segments.append(segment)

                # Ajouter toutes les pièces, même sans événement.
                resultat.append({
                    "id": id_piece,
                    "nom": nom_piece,

                    "evenements": [
                        {
                            "nom": e["nom"],
                            "utilisateur": e["utilisateur"],
                            "etat": e["etat"],
                            "debut": e["debut"],
                            "fin": e["fin"],
                            "temperature": e["temperature"],
                            "couleur": e["couleur"]
                        }
                        for e in evenements
                    ],

                    "segments": segments
                })

            resultat.sort(
                key=lambda p: p["nom"].lower()
            )

            return jsonify({
                "success": True,
                "jour": jour,
                "pieces": resultat
            })

        # --------------------------------------------------
        # LISTE DES EVENEMENTS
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
        # CREATION D'UN EVENEMENT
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
        # MODIFICATION D'UN EVENEMENT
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
        # SUPPRESSION D'UN EVENEMENT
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

            if etat not in ("present", "travail") or not utilisateur or not nom:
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

    # ------------------------------------------------------
    # MÉTHODES UTILITAIRES
    # ------------------------------------------------------

    def _evenement_programme_ce_jour(self, jours, jour):

        """
        Vérifie si un événement est programmé pour le jour demandé.

        Index :
            Lundi    = 0
            Mardi    = 1
            Mercredi = 2
            Jeudi    = 3
            Vendredi = 4
            Samedi   = 5
            Dimanche = 6

        Accepte les valeurs :
            1, 0
            True, False
            "1", "0"
            "true", "false"
        """

        if not isinstance(jours, (list, tuple)):
            return False

        if len(jours) != 7:
            return False

        try:
            valeur = jours[jour]
        except (IndexError, TypeError):
            return False

        if isinstance(valeur, str):
            valeur = valeur.strip().lower()

            return valeur in ("1", "true", "oui", "yes")

        return valeur is True or valeur == 1

    def _evenements_en_dictionnaire(self, valeur):

        if isinstance(valeur, list):

            resultat = {}

            for index, evenement in enumerate(valeur):

                if not isinstance(evenement, dict):
                    continue

                nom = str(
                    evenement.get("nom")
                    or f"evenement_{index + 1}"
                )

                cle = nom
                compteur = 2

                while cle in resultat:
                    cle = f"{nom}_{compteur}"
                    compteur += 1

                resultat[cle] = evenement

            return resultat

        if isinstance(valeur, dict):
            return valeur

        return {}

    def _couleur_evenement(self, identifiant):

        couleurs = [
            "#6484C2",
            "#D99A45",
            "#69A58A",
            "#A17DBB",
            "#D16F75",
            "#42A6B8",
            "#B18B62",
            "#7E9B62",
            "#C477A5",
            "#7389A0"
        ]

        empreinte = hashlib.sha256(
            identifiant.encode("utf-8")
        ).hexdigest()

        index = int(empreinte[:8], 16) % len(couleurs)

        return couleurs[index]

    # ------------------------------------------------------
    # VALIDATION DES EVENEMENTS
    # ------------------------------------------------------

    def _valider_evenement(self, donnees):

        utilisateur = str(
            donnees.get("utilisateur", "")
        ).strip()

        etat = donnees.get("etat")

        nom = str(
            donnees.get("nom", "")
        ).strip()

        debut = str(
            donnees.get("debut", "")
        ).strip()

        fin = str(
            donnees.get("fin", "")
        ).strip()

        pieces = donnees.get("pieces")

        if not utilisateur:
            return "Veuillez sélectionner un utilisateur."

        if etat not in ("present", "travail"):
            return "État invalide."

        if not nom:
            return "Le nom de l'événement est obligatoire."

        if len(nom) > 80:
            return "Le nom de l'événement est trop long."

        if (
            not re.fullmatch(r"\d{2}:\d{2}", debut)
            or not re.fullmatch(r"\d{2}:\d{2}", fin)
        ):
            return "Les horaires doivent être au format HH:MM."

        try:
            heure_debut = datetime.strptime(debut, "%H:%M")
            heure_fin = datetime.strptime(fin, "%H:%M")

        except ValueError:
            return "Horaire invalide."

        if heure_debut >= heure_fin:
            return "L'heure de fin doit être après l'heure de début."

        if not isinstance(pieces, dict) or not pieces:
            return "Sélectionnez au moins une pièce."

        with self.verrou_json:
            data = self.charger_maison()

        if utilisateur not in data["utilisateur"]:
            return "Utilisateur inconnu."

        ids_pieces = {
            str(piece.get("id"))
            for piece in data["maison"].values()
            if isinstance(piece, dict) and piece.get("id")
        }

        for identifiant, temperature in pieces.items():

            if str(identifiant) not in ids_pieces:
                return f"Pièce inconnue : {identifiant}."

            try:
                valeur = float(temperature)

            except (TypeError, ValueError):
                return f"Température invalide pour {identifiant}."

            if not 5 <= valeur <= 30:
                return (
                    f"La température de {identifiant} "
                    "doit être comprise entre 5 et 30 °C."
                )

        if etat == "travail":

            jours = donnees.get("jour")

            if (
                not isinstance(jours, list)
                or len(jours) != 7
                or any(valeur not in (0, 1, False, True) for valeur in jours)
                or not any(jours)
            ):
                return (
                    "Sélectionnez au moins un jour "
                    "pour le mode Travail."
                )

        return None

    # ------------------------------------------------------
    # CONSTRUCTION D'UN EVENEMENT
    # ------------------------------------------------------

    def _construire_evenement(self, donnees):

        etat = donnees["etat"]

        jours = (
            donnees.get("jour")
            if etat == "travail"
            else [1, 1, 1, 1, 1, 1, 1]
        )

        return {
            "nom": donnees["nom"].strip(),

            "jour": [
                1 if valeur else 0
                for valeur in jours
            ],

            "debut": donnees["debut"],
            "fin": donnees["fin"],

            "pieces": {
                str(identifiant): float(temperature)
                for identifiant, temperature in donnees["pieces"].items()
            }
        }

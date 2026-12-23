import json
from json_management import lire_json
from queue import Queue, Empty
from datetime import datetime

from flask import (
    jsonify,
    request,
    Response,
    stream_with_context
)


class RoutesPlanning:

    def _configurer_routes_planning(self):

        # --------------------------------------------------
        # NOTIFICATIONS SSE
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
        # PLANNING GLOBAL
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
                data = lire_json()

            planning = {}

            # Jour précédent.
            # Lundi = 0, dimanche = 6.
            jour_precedent = (jour - 1) % 7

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

                etat_actuel = personne.get("etat")

                if etat_actuel not in ("present", "travail"):
                    continue

                racine = self._evenements_en_dictionnaire(
                    personne.get("evenements", {})
                )

                evenements = self._evenements_en_dictionnaire(
                    racine.get(etat_actuel, {})
                )

                for cle, evenement in evenements.items():

                    if not isinstance(evenement, dict):
                        continue

                    # ------------------------------------------
                    # JOURS DE PROGRAMMATION
                    # ------------------------------------------

                    jours = evenement.get(
                        "jour",
                        [1, 1, 1, 1, 1, 1, 1]
                    )

                    if etat_actuel == "travail":

                        programme_aujourdhui = (
                            self._evenement_programme_ce_jour(
                                jours,
                                jour
                            )
                        )

                        programme_veille = (
                            self._evenement_programme_ce_jour(
                                jours,
                                jour_precedent
                            )
                        )

                    else:

                        # Mode présent :
                        # événement valable tous les jours.
                        programme_aujourdhui = True
                        programme_veille = True

                    if (
                        not programme_aujourdhui
                        and not programme_veille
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

                    # Un événement de durée nulle est ignoré.
                    if debut_minutes == fin_minutes:
                        continue

                    # ------------------------------------------
                    # RÉPARTITION SUR LES JOURNÉES
                    # ------------------------------------------

                    plages = []

                    if debut_minutes < fin_minutes:

                        # Événement classique.
                        # Exemple : 08:00 -> 20:00.

                        if programme_aujourdhui:
                            plages.append((
                                debut_minutes,
                                fin_minutes
                            ))

                    else:

                        # Événement traversant minuit.
                        # Exemple : 22:00 -> 02:00.

                        # Partie du jour de début :
                        # 22:00 -> 24:00.

                        if programme_aujourdhui:
                            plages.append((
                                debut_minutes,
                                1440
                            ))

                        # Partie provenant du jour précédent :
                        # 00:00 -> 02:00.

                        if programme_veille:
                            plages.append((
                                0,
                                fin_minutes
                            ))

                    if not plages:
                        continue

                    # ------------------------------------------
                    # PIÈCES CONCERNÉES
                    # ------------------------------------------

                    pieces = evenement.get("pieces", {})

                    if not isinstance(pieces, dict):
                        continue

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

                        # Une entrée est créée pour chaque
                        # portion visible sur la journée.

                        for debut_plage, fin_plage in plages:

                            evenement_piece = {
                                "identifiant": identifiant,
                                "nom": str(
                                    evenement.get("nom") or cle
                                ),
                                "utilisateur": utilisateur,
                                "etat": etat_actuel,

                                "debut": (
                                    f"{debut_plage // 60:02d}:"
                                    f"{debut_plage % 60:02d}"
                                ),

                                "fin": (
                                    f"{fin_plage // 60:02d}:"
                                    f"{fin_plage % 60:02d}"
                                ),

                                "debut_minutes": debut_plage,
                                "fin_minutes": fin_plage,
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

                # --------------------------------------------------
                # AJOUT VIRTUEL DU FORÇAGE MANUEL
                # --------------------------------------------------

                maintenant = datetime.now()

                if (
                    jour == maintenant.weekday()
                    and piece.get("manuel") is True
                ):
                    try:
                        fin_manuelle = datetime.strptime(
                            piece.get("manuel_fin", ""),
                            "%Y-%m-%dT%H:%M"
                        )

                        temperature_forcage = float(
                            piece.get("consigne_python")
                        )

                        if fin_manuelle > maintenant:

                            debut_minutes = (
                                maintenant.hour * 60
                                + maintenant.minute
                            )

                            if fin_manuelle.date() == maintenant.date():

                                fin_minutes = (
                                    fin_manuelle.hour * 60
                                    + fin_manuelle.minute
                                )

                            else:
                                fin_minutes = 1440

                            if (
                                5 <= temperature_forcage <= 30
                                and debut_minutes < fin_minutes
                            ):

                                evenements.append({
                                    "identifiant": f"forcage|{id_piece}",
                                    "nom": "Forçage",
                                    "utilisateur": "",
                                    "etat": "forcage",
                                    "debut": maintenant.strftime("%H:%M"),
                                    "fin": fin_manuelle.strftime("%H:%M"),
                                    "debut_minutes": debut_minutes,
                                    "fin_minutes": fin_minutes,
                                    "temperature": temperature_forcage,
                                    "couleur": "#e67e22",
                                    "forcage": True
                                })

                    except (ValueError, TypeError):
                        pass

                # --------------------------------------------------
                # TRI DES ÉVÉNEMENTS
                # --------------------------------------------------

                evenements.sort(
                    key=lambda e: (
                        e["debut_minutes"],
                        e["fin_minutes"],
                        e["utilisateur"],
                        e["identifiant"]
                    )
                )

                # --------------------------------------------------
                # LIMITES HORAIRES
                # --------------------------------------------------

                limites = {0, 1440}

                for evenement in evenements:

                    limites.add(evenement["debut_minutes"])
                    limites.add(evenement["fin_minutes"])

                limites = sorted(limites)

                segments = []

                # --------------------------------------------------
                # CONSTRUCTION DES SEGMENTS
                # --------------------------------------------------

                for index in range(len(limites) - 1):

                    debut = limites[index]
                    fin = limites[index + 1]

                    actifs = [
                        e for e in evenements
                        if e["debut_minutes"] <= debut
                        and e["fin_minutes"] >= fin
                    ]

                    # --------------------------------------
                    # PÉRIODE ACTIVE
                    # --------------------------------------

                    if actifs:

                        gagnant = max(
                            actifs,
                            key=lambda e: (
                                e.get("forcage", False),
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
                            "etat": gagnant["etat"],
                            "forcage": gagnant.get("forcage", False)
                        }

                    # --------------------------------------
                    # PÉRIODE INACTIVE
                    # --------------------------------------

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

                    # --------------------------------------
                    # FUSION DES SEGMENTS CONSÉCUTIFS
                    # --------------------------------------

                    if (
                        segments
                        and segments[-1]["identifiant"] == segment["identifiant"]
                        and segments[-1]["temperature"] == segment["temperature"]
                        and segments[-1]["fin"] == segment["debut"]
                        and segments[-1].get("forcage", False)
                            == segment.get("forcage", False)
                    ):

                        segments[-1]["fin"] = segment["fin"]

                    else:
                        segments.append(segment)

                # --------------------------------------------------
                # RÉSULTAT DE LA PIÈCE
                # --------------------------------------------------

                resultat.append({
                    "id": id_piece,
                    "nom": nom_piece,
                    "consigne_python": piece.get("consigne_python"),
                    "manuel": piece.get("manuel") is True,
                    "manuel_fin": piece.get("manuel_fin"),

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

            return jsonify({
                "success": True,
                "jour": jour,
                "mise_a_jour": data.get("mise_a_jour", ""),
                "pieces": resultat
            })
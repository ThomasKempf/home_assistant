
from flask import Flask, render_template, request, jsonify
from pathlib import Path
import json


class Serveur:

    def __init__(self):

        self.app = Flask(__name__)

        # ==================================================
        # CHEMINS DES FICHIERS
        # ==================================================

        self.dossier_application = Path(__file__).parent

        self.dossier_templates = (
            self.dossier_application / "templates"
        )

        self.dossier_config = Path("/config")

        self.fichier_html = (
            self.dossier_templates / "programme.html"
        )

        self.fichier_maison = (
            self.dossier_application / "home_assistant.json"
        )

        self.fichier_programme = (
            self.dossier_application / "programme.json"
        )

        # ==================================================
        # VERIFICATION ET CREATION DES FICHIERS
        # ==================================================

        self.verifier_fichiers()

        self._generer_html()
        self._configurer_routes()


    # ======================================================
    # VERIFICATION DES FICHIERS
    # ======================================================

    def verifier_fichiers(self):

        print()
        print("=" * 50)
        print("VERIFICATION DES FICHIERS")
        print("=" * 50)

        # Dossier templates
        self.dossier_templates.mkdir(
            parents=True,
            exist_ok=True
        )

        print("[OK] Dossier templates")

        # home_assistant.json
        if not self.fichier_maison.exists():

            with self.fichier_maison.open(
                "w",
                encoding="utf-8"
            ) as f:

                json.dump(
                    {"maison": {}},
                    f,
                    ensure_ascii=False,
                    indent=4
                )

            print("[CREATION] home_assistant.json")

        else:

            print("[OK] home_assistant.json")

        # programme.json
        if not self.fichier_programme.exists():

            with self.fichier_programme.open(
                "w",
                encoding="utf-8"
            ) as f:

                json.dump(
                    {},
                    f,
                    ensure_ascii=False,
                    indent=4
                )

            print("[CREATION] programme.json")

        else:

            print("[OK] programme.json")

        # Vérification JSON de la maison
        try:

            with self.fichier_maison.open(
                "r",
                encoding="utf-8"
            ) as f:

                data = json.load(f)

            if not isinstance(data.get("maison"), dict):

                raise ValueError(
                    "La structure maison doit être un dictionnaire."
                )

            print("[OK] Structure home_assistant.json valide")

        except (json.JSONDecodeError, ValueError) as erreur:

            print("[ERREUR] home_assistant.json :", erreur)

            raise RuntimeError(
                "Impossible de charger home_assistant.json. "
                "Vérifie son contenu."
            )

        # Vérification JSON du programme
        try:

            with self.fichier_programme.open(
                "r",
                encoding="utf-8"
            ) as f:

                json.load(f)

            print("[OK] Structure programme.json valide")

        except json.JSONDecodeError as erreur:

            print("[ERREUR] programme.json :", erreur)

            raise RuntimeError(
                "Le fichier programme.json est invalide."
            )

        print("=" * 50)


    # ======================================================
    # GENERATION HTML
    # ======================================================

    def _generer_html(self):

        html = """
<!DOCTYPE html>
<html>

<head>

<meta charset="utf-8">

<meta name="viewport" content="width=device-width, initial-scale=1">

<title>Nouveau Programme</title>

<style>

body {
    font-family: Arial, sans-serif;
    max-width: 900px;
    margin: auto;
    padding: 20px;
}

.bloc {
    margin-bottom: 20px;
}

.piece {
    margin-top: 10px;
    padding: 10px;
    border: 1px solid #cccccc;
    border-radius: 8px;
}

.temperature {
    display: none;
    margin-top: 10px;
}

button {
    margin-top: 20px;
    padding: 10px 30px;
    font-size: 16px;
    cursor: pointer;
}

</style>

</head>

<body>

<h1>Nouveau programme</h1>

<div class="bloc">

    <label>Nom</label><br>

    <input
        type="text"
        id="nom"
        style="width:300px;">

</div>


<div class="bloc">

    <label>Début</label>

    <input
        type="time"
        id="debut"
        required>

    <label style="margin-left:20px;">
        Fin
    </label>

    <input
        type="time"
        id="fin"
        required>

</div>


<h2>Pièces</h2>

{% for nom, piece in pieces.items() %}

<div class="piece">

    <label>

        <input
            type="checkbox"
            class="piece_checkbox"
            value="{{ nom }}"
            onchange="toggleTemperature(this, '{{ piece.id }}')">

        {{ nom }}

    </label>

    <div
        class="temperature"
        id="temp_{{ piece.id }}">

        Température :

        <input
            type="number"
            min="10"
            max="30"
            step="0.5"
            value="20">

        °C

    </div>

</div>

{% endfor %}


<button onclick="creerProgramme()">
    Créer
</button>


<script>


function toggleTemperature(checkbox, id)
{
    let zone = document.getElementById("temp_" + id);

    zone.style.display =
        checkbox.checked ? "block" : "none";
}



async function creerProgramme()
{

    // Récupération des horaires
    const debut = document.getElementById("debut").value;
    const fin = document.getElementById("fin").value;


    // Vérification des horaires
    if (!debut || !fin)
    {
        alert("Veuillez sélectionner une heure de début et de fin.");
        return;
    }


    // Création du programme
    const programme = {

        nom: document.getElementById("nom").value,

        debut: debut,

        fin: fin,

        pieces: {}

    };


    // Récupération des pièces sélectionnées
    document.querySelectorAll(".piece").forEach(piece =>
    {

        const checkbox = piece.querySelector(".piece_checkbox");

        if (checkbox.checked)
        {

            const temperature = piece.querySelector(
                "input[type='number']"
            );

            programme.pieces[checkbox.value] =
                parseFloat(temperature.value);

        }

    });


    // Envoi au serveur Flask via Ingress
    try
    {

        const response = await fetch("creer_programme", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(programme)

        });


        const resultat = await response.json();

        alert(resultat.message);

    }
    catch (erreur)
    {

        alert("Erreur lors de l'enregistrement du programme.");

        console.error(erreur);

    }

}


</script>

</body>
</html>
"""

        self.fichier_html.write_text(
            html,
            encoding="utf-8"
        )


    # ======================================================
    # CHARGEMENT MAISON
    # ======================================================

    def charger_maison(self):

        with self.fichier_maison.open(
            "r",
            encoding="utf-8"
        ) as f:

            return json.load(f)


    # ======================================================
    # CONFIGURATION DES ROUTES
    # ======================================================

    def _configurer_routes(self):

        @self.app.route("/")
        def index():

            data = self.charger_maison()

            return render_template(
                "programme.html",
                pieces=data["maison"]
            )


        @self.app.route(
            "/creer_programme",
            methods=["POST"]
        )
        def creer_programme():

            programme = request.json

            # Vérification des horaires côté serveur
            if not programme.get("debut") or not programme.get("fin"):

                return jsonify({
                    "message": "Les horaires de début et de fin sont obligatoires."
                }), 400


            # Vérification des données
            if not isinstance(programme.get("pieces"), dict):

                return jsonify({
                    "message": "Les pièces sélectionnées sont invalides."
                }), 400


            # Chemin du fichier JSON
            fichier_json = self.fichier_programme


            # Enregistrement du programme
            with fichier_json.open(
                "w",
                encoding="utf-8"
            ) as f:

                json.dump(
                    programme,
                    f,
                    ensure_ascii=False,
                    indent=4
                )


            print()
            print("=" * 50)
            print("NOUVEAU PROGRAMME ENREGISTRÉ")

            print(
                json.dumps(
                    programme,
                    ensure_ascii=False,
                    indent=4
                )
            )

            print("Fichier :", fichier_json)
            print("=" * 50)
            print()


            return jsonify({
                "message": "Programme enregistré avec succès !"
            })


    # ======================================================
    # DEMARRAGE
    # ======================================================

    def start(self):

        self.app.run(
            host="0.0.0.0",
            port=8099,
            debug=False
        )


# ==========================================================
# PROGRAMME PRINCIPAL
# ==========================================================

if __name__ == "__main__":

    serveur = Serveur()

    serveur.start()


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

    # ==================================================
    # VERIFICATION DES FICHIERS
    # ==================================================

    def verifier_fichiers(self):

        self.dossier_templates.mkdir(
            parents=True,
            exist_ok=True
        )

        if not self.fichier_maison.exists():

            with open(
                self.fichier_maison,
                "w",
                encoding="utf-8"
            ) as f:

                json.dump(
                    {"maison": {}},
                    f,
                    indent=4,
                    ensure_ascii=False
                )

            print("home_assistant.json créé.")

        if not self.fichier_programme.exists():

            with open(
                self.fichier_programme,
                "w",
                encoding="utf-8"
            ) as f:

                json.dump(
                    {},
                    f,
                    indent=4,
                    ensure_ascii=False
                )

            print("programme.json créé.")

        # Vérification du JSON de la maison

        try:

            with open(
                self.fichier_maison,
                "r",
                encoding="utf-8"
            ) as f:

                data = json.load(f)

            if "maison" not in data:
                raise ValueError(
                    "La clé 'maison' est absente."
                )

            if not isinstance(data["maison"], dict):
                raise ValueError(
                    "La clé 'maison' doit être un dictionnaire."
                )

        except Exception as e:

            raise RuntimeError(
                f"Erreur dans home_assistant.json : {e}"
            )

        # Vérification du programme

        try:

            with open(
                self.fichier_programme,
                "r",
                encoding="utf-8"
            ) as f:

                json.load(f)

        except Exception as e:

            raise RuntimeError(
                f"Erreur dans programme.json : {e}"
            )

    # ==================================================
    # LECTURE DE LA MAISON
    # ==================================================

    def charger_maison(self):

        with open(
            self.fichier_maison,
            "r",
            encoding="utf-8"
        ) as f:

            return json.load(f)

    # ==================================================
    # GENERATION HTML
    # ==================================================

    def _generer_html(self):

        html = """
<!DOCTYPE html>
<html lang="fr">

<head>

<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1.0">

<title>Programmation chauffage</title>

<style>

body {
    font-family: Arial, sans-serif;
    background: #202124;
    color: white;
    padding: 20px;
    margin: 0;
}

.container {
    max-width: 600px;
    margin: auto;
}

h1 {
    text-align: center;
}

input, button {
    box-sizing: border-box;
    padding: 12px;
    margin-top: 8px;
    border-radius: 8px;
    border: none;
}

input {
    width: 100%;
}

.piece {
    background: #303134;
    padding: 12px;
    margin: 10px 0;
    border-radius: 10px;
}

.piece label {
    display: flex;
    align-items: center;
    gap: 10px;
}

.piece input[type="checkbox"] {
    width: auto;
    margin: 0;
}

.temperature {
    display: none;
    margin-top: 10px;
}

.temperature input {
    width: 100%;
}

button {
    width: 100%;
    background: #03a9f4;
    color: white;
    font-size: 16px;
    cursor: pointer;
}

</style>

</head>

<body>

<div class="container">

<h1>Programmation chauffage</h1>

<label>Nom du programme</label>

<input
    type="text"
    id="nom"
    placeholder="Nom du programme"
>

<label>Heure de début</label>

<input
    type="time"
    id="debut"
>

<label>Heure de fin</label>

<input
    type="time"
    id="fin"
>

<h2>Pièces</h2>

<div id="pieces">

{% for nom, piece in pieces.items() %}

<div class="piece">

    <label>

        <input
            type="checkbox"
            class="selection"
            value="{{ piece.id }}"
            onchange="toggleTemperature(this)"
        >

        {{ nom }}

    </label>

    <div class="temperature">

        <label>Température souhaitée (°C)</label>

        <input
            type="number"
            class="temp"
            min="5"
            max="30"
            step="0.5"
            value="19"
        >

    </div>

</div>

{% endfor %}

</div>

<button onclick="creerProgramme()">
    Créer le programme
</button>

</div>

<script>

function toggleTemperature(checkbox) {

    const temperature =
        checkbox.closest(".piece").querySelector(".temperature");

    temperature.style.display =
        checkbox.checked ? "block" : "none";
}


async function creerProgramme() {

    const nom = document.getElementById("nom").value;
    const debut = document.getElementById("debut").value;
    const fin = document.getElementById("fin").value;

    if (!nom || !debut || !fin) {

        alert("Veuillez remplir tous les champs.");
        return;
    }

    if (debut >= fin) {

        alert("L'heure de fin doit être après l'heure de début.");
        return;
    }

    const pieces = [];

    document.querySelectorAll(".piece").forEach(piece => {

        const checkbox = piece.querySelector(".selection");

        if (checkbox.checked) {

            const temperature =
                piece.querySelector(".temp").value;

            if (!temperature || Number(temperature) < 5 ||
                Number(temperature) > 30) {
                return;
            }

            pieces.push({

                id: checkbox.value,

                temperature: parseFloat(temperature)

            });

        }

    });

    if (pieces.length === 0) {

        alert("Sélectionnez au moins une pièce avec une température valide.");
        return;
    }

    const programme = {

        nom: nom,
        debut: debut,
        fin: fin,
        pieces: pieces

    };

    try {

        const reponse = await fetch(
            "/flask/creer_programme",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(programme)
            }
        );

        const resultat = await reponse.json();

        if (resultat.success) {

            alert("Programme créé avec succès !");

        } else {

            alert(resultat.message || "Erreur.");

        }

    } catch (erreur) {

        alert("Impossible de contacter le serveur Flask.");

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

    # ==================================================
    # ROUTES FLASK
    # ==================================================

    def _configurer_routes(self):

        @self.app.route("/test")
        def test():

            return "FLASK ACCESSIBLE - OK"

        @self.app.route("/")
        def accueil():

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

            try:

                programme = request.get_json()

                if not programme:
                    return jsonify({
                        "success": False,
                        "message": "Données manquantes."
                    }), 400

                if not programme.get("nom"):
                    return jsonify({
                        "success": False,
                        "message": "Nom manquant."
                    }), 400

                debut = programme.get("debut")
                fin = programme.get("fin")

                if not debut or not fin or debut >= fin:
                    return jsonify({
                        "success": False,
                        "message": "Horaires invalides."
                    }), 400

                if not programme.get("pieces"):
                    return jsonify({
                        "success": False,
                        "message": "Aucune pièce sélectionnée."
                    }), 400

                with open(
                    self.fichier_programme,
                    "w",
                    encoding="utf-8"
                ) as f:

                    json.dump(
                        programme,
                        f,
                        indent=4,
                        ensure_ascii=False
                    )

                print("Programme enregistré :")

                print(json.dumps(
                    programme,
                    indent=4,
                    ensure_ascii=False
                ))

                return jsonify({
                    "success": True,
                    "message": "Programme créé."
                })

            except Exception as e:

                print("Erreur :", e)

                return jsonify({
                    "success": False,
                    "message": str(e)
                }), 500

    # ==================================================
    # DEMARRAGE
    # ==================================================

    def demarrer(self):

        print("====================================")
        print("SERVEUR FLASK")
        print("====================================")
        print("Adresse locale : http://127.0.0.1:5000")
        print("Test           : http://127.0.0.1:5000/test")
        print("====================================")

        self.app.run(
            host="127.0.0.1",
            port=5000,
            debug=False,
            use_reloader=False,
            threaded=True
        )


if __name__ == "__main__":

    serveur = Serveur()

    serveur.demarrer()

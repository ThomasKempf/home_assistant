from flask import Flask, render_template, request, jsonify
from pathlib import Path
import json

# =====================================================
# Configuration
# =====================================================

DOSSIER_TEMPLATES = Path("templates")
FICHIER_HTML = DOSSIER_TEMPLATES / "programme.html"

DOSSIER_TEMPLATES.mkdir(exist_ok=True)

# =====================================================
# Génération automatique du HTML
# =====================================================

if not FICHIER_HTML.exists():

    FICHIER_HTML.write_text(
        """
<!DOCTYPE html>
<html>

<head>

<meta charset="utf-8">

<title>Nouveau Programme</title>

<style>

body{
    font-family: Arial, sans-serif;
    max-width: 900px;
    margin: auto;
    padding: 20px;
}

.bloc{
    margin-bottom: 20px;
}

.piece{
    margin-top: 10px;
    padding: 10px;
    border: 1px solid #ddd;
    border-radius: 8px;
}

.temperature{
    display:none;
    margin-left: 30px;
}

button{
    margin-top:20px;
    padding:10px 30px;
    font-size:16px;
}

</style>

</head>

<body>

<h1>Nouveau programme</h1>

<div class="bloc">

<label>Nom</label>
<br>

<input
    type="text"
    id="nom"
    style="width:300px;">

</div>

<div class="bloc">

<label>Début</label>

<input
    type="time"
    id="debut">

<label>Fin</label>

<input
    type="time"
    id="fin">

</div>

<h2>Pièces</h2>

{% for nom, piece in pieces.items() %}

<div class="piece">

<label>

<input
    type="checkbox"
    class="piece_checkbox"
    value="{{ nom }}"
    onchange="afficherTemperature(this, '{{ piece.id }}')">

{{ nom }}

</label>

<div
    class="temperature"
    id="temp_{{ piece.id }}">

    Température :

    <input
        type="number"
        step="0.5"
        min="10"
        max="30"
        value="20">

    °C

</div>

</div>

{% endfor %}

<button onclick="creerProgramme()">
Créer
</button>

<script>

function afficherTemperature(checkbox, id)
{
    let temp =
        document.getElementById(
            "temp_" + id
        );

    temp.style.display =
        checkbox.checked
        ? "block"
        : "none";
}

async function creerProgramme()
{
    const programme = {

        nom:
            document.getElementById("nom").value,

        debut:
            document.getElementById("debut").value,

        fin:
            document.getElementById("fin").value,

        pieces: {}

    };

    document
    .querySelectorAll(".piece")
    .forEach(piece =>
    {
        const checkbox =
            piece.querySelector(
                ".piece_checkbox"
            );

        if(checkbox.checked)
        {
            const temperature =
                piece.querySelector(
                    "input[type='number']"
                );

            programme.pieces[
                checkbox.value
            ] = parseFloat(
                temperature.value
            );
        }
    });

    const response = await fetch(
        "/creer_programme",
        {
            method: "POST",
            headers:
            {
                "Content-Type":
                "application/json"
            },
            body:
                JSON.stringify(
                    programme
                )
        }
    );

    const resultat =
        await response.json();

    alert(resultat.message);
}

</script>

</body>

</html>
""",
        encoding="utf-8",
    )

# =====================================================
# Flask
# =====================================================

app = Flask(__name__)

# =====================================================
# Chargement home_assistant.json
# =====================================================

def charger_maison():

    with open(
        "home_assistant.json",
        "r",
        encoding="utf-8"
    ) as f:

        return json.load(f)

# =====================================================
# Page principale
# =====================================================

@app.route("/")
def programme():

    data = charger_maison()

    return render_template(
        "programme.html",
        pieces=data["maison"]
    )

# =====================================================
# Création programme
# =====================================================

@app.route(
    "/creer_programme",
    methods=["POST"]
)
def creer_programme():

    programme = request.json

    print()
    print("="*50)
    print("NOUVEAU PROGRAMME")
    print(
        json.dumps(
            programme,
            indent=4,
            ensure_ascii=False
        )
    )
    print("="*50)
    print()

    return jsonify(
        {
            "message":
            "Programme créé"
        }
    )

# =====================================================
# Main
# =====================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
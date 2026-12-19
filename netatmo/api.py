"""Client Netatmo, renouvellement OAuth et limitation des requêtes inutiles."""
import json
import os
import threading
from pathlib import Path
import requests
from . import config

DOSSIER = Path(__file__).resolve().parent
FICHIER_TOKENS = DOSSIER / 'tokens.json'
VERROU_TOKENS = threading.RLock()
CLIENT_ID = os.environ.get('NETATMO_CLIENT_ID', "6b24f47a8b101cac9e00e7a9")
CLIENT_SECRET = os.environ.get('NETATMO_CLIENT_SECRET', "8tiRfFFaNiYbMG4PiKXNiMpJedq7sjh1oxQf3")
NETATMO_ACCESS_TOKEN = os.environ.get('NETATMO_ACCESS_TOKEN', "67684f6a50f9cffbfa0b3d9f|24720fb5d2ef2a00631685e5e66abbc9")
REFRSH_TOKEN = os.environ.get('NETATMO_REFRESH_TOKEN', "67684f6a50f9cffbfa0b3d9f|5f28b6f90dd95a4db524604e5c5d46d3")

def charger_tokens():
    global NETATMO_ACCESS_TOKEN, REFRSH_TOKEN

    # Si le fichier existe, charger les tokens
    if FICHIER_TOKENS.exists():

        with FICHIER_TOKENS.open("r", encoding="utf-8") as f:
            valeurs = json.load(f)

        NETATMO_ACCESS_TOKEN = valeurs["access_token"]
        REFRSH_TOKEN = valeurs["refresh_token"]

    # Sinon, créer le fichier avec les tokens actuels
    else:

        if not NETATMO_ACCESS_TOKEN or not REFRSH_TOKEN:
            raise RuntimeError(
                "Impossible de créer tokens.json : "
                "les tokens Netatmo ne sont pas configurés."
            )

        sauvegarder_tokens(
            NETATMO_ACCESS_TOKEN,
            REFRSH_TOKEN
        )

        print("Fichier tokens.json créé.")
        

def sauvegarder_tokens(access_token, refresh_token):
    temporaire = FICHIER_TOKENS.with_suffix('.json.tmp')
    try:
        with temporaire.open('w', encoding='utf-8') as f:
            json.dump({'access_token': access_token, 'refresh_token': refresh_token}, f, indent=4)
        try:
            os.chmod(temporaire, 0o600)
        except OSError:
            pass
        os.replace(temporaire, FICHIER_TOKENS)
    finally:
        if temporaire.exists():
            temporaire.unlink()

def renouveler_token():
    global NETATMO_ACCESS_TOKEN, REFRSH_TOKEN
    if not all((CLIENT_ID, CLIENT_SECRET, REFRSH_TOKEN)):
        raise RuntimeError('CLIENT_ID, CLIENT_SECRET ou refresh token Netatmo manquant')
    reponse = requests.post('https://api.netatmo.com/oauth2/token', data={
        'grant_type': 'refresh_token', 'refresh_token': REFRSH_TOKEN,
        'client_id': CLIENT_ID, 'client_secret': CLIENT_SECRET
    }, timeout=20)
    if not reponse.ok:

        print("\nERREUR API NETATMO")
        print("Code HTTP :", reponse.status_code)

        try:
            erreur = reponse.json().get("error", {})

            print("Code Netatmo :", erreur.get("code"))
            print("Message :", erreur.get("message"))

        except ValueError:
            print("Réponse non JSON")

        reponse.raise_for_status()
    valeurs = reponse.json()
    nouveau_access = valeurs['access_token']
    nouveau_refresh = valeurs['refresh_token']
    sauvegarder_tokens(nouveau_access, nouveau_refresh)
    NETATMO_ACCESS_TOKEN = nouveau_access
    REFRSH_TOKEN = nouveau_refresh

def api(endpoint, params=None, afficher: bool = False):
    with VERROU_TOKENS:

        if not NETATMO_ACCESS_TOKEN:
            raise RuntimeError(
                "NETATMO_ACCESS_TOKEN absent "
                "(variable environnement ou tokens.json)"
            )

        url = f"{config.NETATMO_API_URL}/{endpoint}"

        def envoyer():
            return requests.get(
                url,
                headers={
                    "Authorization": f"Bearer {NETATMO_ACCESS_TOKEN}"
                },
                params=params,
                timeout=20
            )

        # Première tentative
        reponse = envoyer()

        # Token potentiellement expiré ou invalide
        if reponse.status_code in (401, 403):

            try:
                erreur = reponse.json().get("error", {})
                if not isinstance(erreur, dict):
                    erreur = {}
            except ValueError:
                erreur = {}

            code = erreur.get("code")
            message = str(erreur.get("message", ""))

            if afficher:
                print("\nERREUR AUTHENTIFICATION NETATMO")
                print("HTTP :", reponse.status_code)
                print("Code Netatmo :", code)
                print("Message :", message)

            # Renouvellement automatique
            if (
                str(code) in ("2", "3")
                or "access token expired" in message.casefold()
                or "invalid access token" in message.casefold()
                or reponse.status_code == 401
            ):

                if afficher:
                    print("Renouvellement du token Netatmo...")

                renouveler_token()

                if afficher:
                    print("Token renouvelé. Nouvelle tentative.")

                # Deuxième tentative avec le nouveau token
                reponse = envoyer()

        # Gestion des erreurs restantes
        if reponse.status_code != 200:

            print("ERREUR NETATMO")
            print("Code HTTP :", reponse.status_code)

            try:
                erreur = reponse.json()
                print("Réponse API :", erreur)
            except ValueError:
                print("Réponse API non JSON")

        reponse.raise_for_status()

        resultat = reponse.json()

        if resultat.get("status") != "ok":
            raise RuntimeError(
                f"Erreur API Netatmo : {resultat}"
            )

        return resultat.get("body", {})

def test_homestatus(home_id=None, afficher:bool=False):
    from .pieces import liste_pieces
    if home_id is None:
        pieces = liste_pieces()
        if not pieces:
            raise ValueError('Aucune maison Netatmo')
        home_id = pieces[0]['home_id']
    data = api('homestatus', {'home_id': home_id})
    if afficher: 
        for piece in data.get('home', {}).get('rooms', []):
            print(piece.get('id'), piece.get('therm_measured_temperature'))

charger_tokens()

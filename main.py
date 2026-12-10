import requests
import time

# HA_URL = "http://127.0.0.1:8123"


# Adresse de Home Assistant
HA_URL = "http://89.92.164.147:49152"
# Jeton d'accès longue durée
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiI4YzAzYmQ1YzAwMDU0NWEzYmJmOTE2NDE1Y2YxZWZjYiIsImlhdCI6MTc5NjkwNzk3OSwiZXhwIjoyMTEyMjY3OTc5fQ.bX34GN7eq_2uYNZhavj7tZZpVo1bjXouF9Z1hpgCTt0"


# Entité à lire
list_utilisateur = "input_select.utilisateur"

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

def refrech_utilisateur(utilisateur : str) -> None:
    """
    Récupère la valeur actuelle de l'entité input_select.utilisateur depuis Home Assistant.

    :param utilisateur: L'utilisateur actif actuel (peut être None au début).
    :return: La valeur actuelle de l'entité input_select.utilisateur.
    """
    response = requests.get(
        f"{HA_URL}/api/states/{list_utilisateur}",
        headers=headers,
        timeout=10  
    )
    response.raise_for_status()
    data = response.json()
    valeur_actuelle = data["state"]
    if valeur_actuelle != utilisateur:
        print(valeur_actuelle)
        utilisateur = valeur_actuelle
    return utilisateur


def main():
    utilisateur_acitf = None
    print("Surveillance démarrée...")
    while True:
        utilisateur_acitf = refrech_utilisateur(utilisateur_acitf)
        time.sleep(1)

if __name__ == "__main__":
    main()
import requests


# HA_URL = "http://127.0.0.1:8123"


# Adresse de Home Assistant
HA_URL = "http://89.92.164.147:49152"
# Jeton d'accès longue durée
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiI4YzAzYmQ1YzAwMDU0NWEzYmJmOTE2NDE1Y2YxZWZjYiIsImlhdCI6MTc5NjkwNzk3OSwiZXhwIjoyMTEyMjY3OTc5fQ.bX34GN7eq_2uYNZhavj7tZZpVo1bjXouF9Z1hpgCTt0"



# Entité à lire
ENTITY_ID = "input_select.utilisateur"

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

response = requests.get(
    f"{HA_URL}/api/states/{ENTITY_ID}",
    headers=headers
)

if response.status_code == 200:
    data = response.json()

    options = data["attributes"]["options"]

    print("Liste des utilisateurs :")

    for utilisateur in options:
        print(utilisateur)
else:
    print("Erreur :", response.status_code, response.text)
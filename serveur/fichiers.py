from json_management import lire_json, ecrire_json


class GestionFichiers:

    def verifier_fichiers(self):
        self.dossier_templates.mkdir(parents=True, exist_ok=True)

        if not self.fichier_maison.exists():
            raise FileNotFoundError(
                f"Le fichier {self.fichier_maison} est introuvable. "
                "Il doit se trouver à la racine du projet, à côté de main.py."
            )

        try:
            data = lire_json()
        except Exception as erreur:
            raise RuntimeError(
                f"Impossible de lire home_assistant.json : {erreur}"
            ) from erreur

        if not isinstance(data, dict):
            raise ValueError("La racine de home_assistant.json doit être un objet JSON.")

        if not isinstance(data.get("utilisateur"), dict):
            raise ValueError("La clé 'utilisateur' doit contenir un objet JSON.")

        if not isinstance(data.get("maison"), dict):
            raise ValueError("La clé 'maison' doit contenir un objet JSON.")

import json


class GestionFichiers:

    def verifier_fichiers(self):
        self.dossier_templates.mkdir(parents=True, exist_ok=True)

        if not self.fichier_maison.exists():
            raise FileNotFoundError(
                f"Le fichier {self.fichier_maison} est introuvable. "
                "Il doit se trouver à la racine du projet, à côté de main.py."
            )

        try:
            with self.fichier_maison.open("r", encoding="utf-8") as fichier:
                data = json.load(fichier)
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

        if not self.fichier_programme.exists():
            with self.fichier_programme.open("w", encoding="utf-8") as fichier:
                json.dump({}, fichier, indent=4, ensure_ascii=False)

    def charger_maison(self):
        with self.fichier_maison.open("r", encoding="utf-8") as fichier:
            return json.load(fichier)

    def sauvegarder_maison(self, data):
        # Écriture temporaire puis remplacement : évite un JSON partiellement écrit.
        temporaire = self.fichier_maison.with_suffix(
            self.fichier_maison.suffix + ".tmp"
        )
        with temporaire.open("w", encoding="utf-8") as fichier:
            json.dump(data, fichier, indent=4, ensure_ascii=False)
            fichier.write("\n")
        temporaire.replace(self.fichier_maison)

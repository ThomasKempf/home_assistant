"""Lecture et écriture atomique du fichier de configuration."""
import json
import os
from pathlib import Path


def chemin_fichier(fichier):
    return Path(fichier).resolve()


def charger(fichier):
    with chemin_fichier(fichier).open(encoding="utf-8") as flux:
        donnees = json.load(flux)
    if not isinstance(donnees, dict) or not isinstance(donnees.get("maison"), dict) or not isinstance(donnees.get("utilisateur"), dict):
        raise ValueError("Le JSON doit contenir les objets 'maison' et 'utilisateur'.")
    return donnees


def sauvegarder(fichier, donnees):
    chemin = chemin_fichier(fichier)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    try:
        with temporaire.open("w", encoding="utf-8") as flux:
            json.dump(donnees, flux, indent=4, ensure_ascii=False)
            flux.write("\n")
        os.replace(temporaire, chemin)
    finally:
        if temporaire.exists():
            temporaire.unlink()

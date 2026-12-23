#!/usr/bin/env python3

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

CATEGORIES: dict[str, frozenset[str]] = {
    "Images": frozenset(
        {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".tif", ".tiff", ".heic", ".heif", ".raw"}
    ),
    "Documents": frozenset(
        {".pdf", ".doc", ".docx", ".odt", ".ott", ".txt", ".rtf", ".md", ".xls", ".xlsx", ".ods", ".csv", ".ppt", ".pptx", ".odp", ".epub"}
    ),
    "Vidéos": frozenset(
        {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv", ".m4v", ".mpg", ".mpeg"}
    ),
    "Audio": frozenset({".mp3", ".wav", ".flac", ".ogg", ".oga", ".m4a", ".aac", ".wma"}),
    "Archives": frozenset({".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".rar"}),
}


@dataclass(frozen=True)
class Operation:
    source: Path
    destination: Path


def categorie_pour(fichier: Path) -> str:
    extension = fichier.suffix.lower()
    for categorie, extensions in CATEGORIES.items():
        if extension in extensions:
            return categorie
    return "Autres"


def dossier_telechargements() -> Path:
    domicile = Path.home()
    try:
        resultat = subprocess.run(
            ["xdg-user-dir", "DOWNLOAD"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        chemin_brut = resultat.stdout.strip()
        if resultat.returncode == 0 and chemin_brut:
            chemin = Path(chemin_brut).expanduser()
            if chemin.is_dir() and chemin != domicile:
                return chemin
    except (OSError, subprocess.SubprocessError):
        pass

    for nom in ("Téléchargements", "Downloads"):
        chemin = domicile / nom
        if chemin.is_dir():
            return chemin
    return domicile / "Téléchargements"


def destination_disponible(source: Path, dossier: Path, reservees: set[Path]) -> Path:
    compteur = 0
    while True:
        nom = source.name if compteur == 0 else f"{source.stem}_{compteur}{source.suffix}"
        destination = dossier / nom
        if not destination.exists() and not destination.is_symlink() and destination not in reservees:
            return destination
        compteur += 1


def planifier_operations(dossier: Path) -> list[Operation]:
    operations = []
    reservees: set[Path] = set()
    for source in sorted(dossier.iterdir(), key=lambda chemin: chemin.name.casefold()):
        if source.name.startswith(".") or source.is_symlink() or not source.is_file():
            continue
        dossier_categorie = dossier / categorie_pour(source)
        destination = destination_disponible(source, dossier_categorie, reservees)
        reservees.add(destination)
        operations.append(Operation(source=source, destination=destination))
    return operations


def organiser(dossier: Path, appliquer: bool = False, sortie: TextIO | None = None) -> int:
    if sortie is None:
        sortie = sys.stdout
    if not dossier.is_dir():
        raise NotADirectoryError(f"Dossier introuvable ou invalide : {dossier}")

    operations = planifier_operations(dossier)
    erreurs = 0
    for operation in operations:
        if appliquer:
            try:
                operation.destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(operation.source), str(operation.destination))
            except (OSError, shutil.Error) as erreur:
                erreurs += 1
                print(f"Erreur pour {operation.source.name} : {erreur}", file=sys.stderr)
                continue

        action = "Déplacé" if appliquer else "Simulation"
        destination = operation.destination.relative_to(dossier)
        print(f"{action} : {operation.source.name} -> {destination}", file=sortie)

    if not operations:
        print("Aucun fichier à ranger.", file=sortie)
    elif appliquer:
        print(f"{len(operations) - erreurs} fichier(s) déplacé(s), {erreurs} erreur(s).", file=sortie)
    else:
        print(f"{len(operations)} fichier(s) à ranger. Simulation : aucun changement effectué.", file=sortie)
    return erreurs


def main(arguments: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(
        description="Range les fichiers du dossier Téléchargements par type, sans écraser les doublons."
    )
    parseur.add_argument(
        "--dossier",
        type=Path,
        help="Dossier à ranger. Par défaut, le dossier Téléchargements d'Ubuntu est détecté automatiquement.",
    )
    parseur.add_argument(
        "--appliquer",
        action="store_true",
        help="Effectue les déplacements. Sans cette option, le script se contente de simuler.",
    )
    args = parseur.parse_args(arguments)
    dossier = (args.dossier or dossier_telechargements()).expanduser()

    try:
        erreurs = organiser(dossier, appliquer=args.appliquer)
    except (OSError, shutil.Error) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())

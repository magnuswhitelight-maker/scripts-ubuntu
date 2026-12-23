import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rangeur_telechargements import (
    categorie_pour,
    dossier_telechargements,
    organiser,
    planifier_operations,
)


class RangeurTelechargementsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporaire = tempfile.TemporaryDirectory()
        self.dossier = Path(self.temporaire.name)

    def tearDown(self) -> None:
        self.temporaire.cleanup()

    def creer_fichier(self, nom: str, contenu: str = "contenu") -> Path:
        chemin = self.dossier / nom
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(contenu, encoding="utf-8")
        return chemin

    def test_classifie_les_extensions_sans_tenir_compte_de_la_casse(self) -> None:
        self.assertEqual(categorie_pour(Path("photo.JPG")), "Images")
        self.assertEqual(categorie_pour(Path("rapport.pdf")), "Documents")
        self.assertEqual(categorie_pour(Path("film.mkv")), "Vidéos")
        self.assertEqual(categorie_pour(Path("musique.mp3")), "Audio")
        self.assertEqual(categorie_pour(Path("archive.zip")), "Archives")
        self.assertEqual(categorie_pour(Path("paquet.deb")), "Autres")

    def test_simulation_ne_modifie_rien(self) -> None:
        photo = self.creer_fichier("photo.jpg")
        document = self.creer_fichier("document.pdf")
        sortie = io.StringIO()

        erreurs = organiser(self.dossier, sortie=sortie)

        self.assertEqual(erreurs, 0)
        self.assertTrue(photo.exists())
        self.assertTrue(document.exists())
        self.assertFalse((self.dossier / "Images").exists())
        self.assertFalse((self.dossier / "Documents").exists())
        self.assertIn("Simulation", sortie.getvalue())
        self.assertIn("2 fichier(s)", sortie.getvalue())

    def test_application_range_les_fichiers_et_ignore_les_elements_exclus(self) -> None:
        photo = self.creer_fichier("photo.jpg", "photo")
        self.creer_fichier("document.pdf", "document")
        self.creer_fichier("film.mkv", "film")
        self.creer_fichier("musique.mp3", "musique")
        self.creer_fichier("archive.zip", "archive")
        self.creer_fichier("paquet.deb", "paquet")
        self.creer_fichier(".cache", "caché")
        self.creer_fichier("Dossier/fichier.txt", "dans un sous-dossier")
        lien = self.dossier / "lien.jpg"
        lien.symlink_to(photo)
        sortie = io.StringIO()

        erreurs = organiser(self.dossier, appliquer=True, sortie=sortie)

        self.assertEqual(erreurs, 0)
        self.assertEqual((self.dossier / "Images/photo.jpg").read_text(encoding="utf-8"), "photo")
        self.assertEqual((self.dossier / "Documents/document.pdf").read_text(encoding="utf-8"), "document")
        self.assertEqual((self.dossier / "Vidéos/film.mkv").read_text(encoding="utf-8"), "film")
        self.assertEqual((self.dossier / "Audio/musique.mp3").read_text(encoding="utf-8"), "musique")
        self.assertEqual((self.dossier / "Archives/archive.zip").read_text(encoding="utf-8"), "archive")
        self.assertEqual((self.dossier / "Autres/paquet.deb").read_text(encoding="utf-8"), "paquet")
        self.assertTrue((self.dossier / ".cache").exists())
        self.assertTrue((self.dossier / "Dossier/fichier.txt").exists())
        self.assertTrue(lien.is_symlink())

    def test_conserve_les_doublons_existants(self) -> None:
        self.creer_fichier("photo.jpg", "nouveau")
        self.creer_fichier("Images/photo.jpg", "existant")

        erreurs = organiser(self.dossier, appliquer=True, sortie=io.StringIO())

        self.assertEqual(erreurs, 0)
        self.assertEqual((self.dossier / "Images/photo.jpg").read_text(encoding="utf-8"), "existant")
        self.assertEqual((self.dossier / "Images/photo_1.jpg").read_text(encoding="utf-8"), "nouveau")

    def test_reserve_les_destinations_pendant_la_planification(self) -> None:
        self.creer_fichier("photo.jpg", "premier")
        self.creer_fichier("photo_1.jpg", "second")
        self.creer_fichier("Images/photo.jpg", "existant")

        operations = planifier_operations(self.dossier)

        self.assertEqual(
            [operation.destination.name for operation in operations],
            ["photo_1.jpg", "photo_1_1.jpg"],
        )
        erreurs = organiser(self.dossier, appliquer=True, sortie=io.StringIO())
        self.assertEqual(erreurs, 0)
        self.assertEqual((self.dossier / "Images/photo.jpg").read_text(encoding="utf-8"), "existant")
        self.assertEqual((self.dossier / "Images/photo_1.jpg").read_text(encoding="utf-8"), "premier")
        self.assertEqual((self.dossier / "Images/photo_1_1.jpg").read_text(encoding="utf-8"), "second")

    def test_refuse_un_dossier_inexistant(self) -> None:
        with self.assertRaises(NotADirectoryError):
            organiser(self.dossier / "absent", sortie=io.StringIO())

    def test_detecte_le_dossier_xdg(self) -> None:
        personnalise = self.dossier / "MesTelechargements"
        personnalise.mkdir()
        with (
            patch("rangeur_telechargements.Path.home", return_value=self.dossier),
            patch("rangeur_telechargements.subprocess.run") as executer,
        ):
            executer.return_value = subprocess.CompletedProcess(
                args=["xdg-user-dir", "DOWNLOAD"],
                returncode=0,
                stdout=f"{personnalise}\n",
                stderr="",
            )
            self.assertEqual(dossier_telechargements(), personnalise)

    def test_utilise_downloads_en_repli(self) -> None:
        downloads = self.dossier / "Downloads"
        downloads.mkdir()
        with (
            patch("rangeur_telechargements.Path.home", return_value=self.dossier),
            patch("rangeur_telechargements.subprocess.run", side_effect=OSError),
        ):
            self.assertEqual(dossier_telechargements(), downloads)


if __name__ == "__main__":
    unittest.main()

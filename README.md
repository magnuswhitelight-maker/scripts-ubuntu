# Scripts Ubuntu

Scripts utilitaires pour Ubuntu.

## Rangeur de Téléchargements

`rangeur_telechargements.py` range les fichiers situés à la racine du dossier Téléchargements. Il ne traite pas les sous-dossiers et ignore les fichiers cachés ainsi que les liens symboliques.

| Dossier créé | Types de fichiers |
| --- | --- |
| `Images` | JPG, PNG, GIF, WebP, SVG, TIFF, HEIC, RAW, etc. |
| `Documents` | PDF, OpenDocument, Word, Excel, PowerPoint, TXT, CSV, EPUB, etc. |
| `Vidéos` | MP4, MKV, AVI, MOV, WebM, etc. |
| `Audio` | MP3, WAV, FLAC, OGG, M4A, AAC, etc. |
| `Archives` | ZIP, TAR, GZ, BZ2, XZ, 7z, RAR |
| `Autres` | Tous les autres fichiers, notamment les paquets DEB |

Le dossier est détecté avec `xdg-user-dir DOWNLOAD`, puis avec les replis `~/Téléchargements` et `~/Downloads`.

### Utilisation

Vérifier les déplacements sans rien modifier :

```bash
python3 rangeur_telechargements.py
```

Effectuer le rangement :

```bash
python3 rangeur_telechargements.py --appliquer
```

Utiliser un autre dossier :

```bash
python3 rangeur_telechargements.py --dossier "/chemin/vers/le/dossier" --appliquer
```

Les doublons sont renommés avec un suffixe `_1`, `_2`, etc. Aucun fichier existant n'est écrasé.

### Tests

```bash
python3 -m unittest discover -s tests -v
```

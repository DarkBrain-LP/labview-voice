"""Sépare un morceau en 4 pistes avec Demucs, pour LabVIEW.

Utilisation :
    python separer_pistes.py MORCEAU.wav

Résultat, dans Test/audio/stems/<nom du morceau>/ :
    vocals_4.wav  la voix
    drums.wav     la batterie
    bass.wav      la basse
    other.wav     le reste
    pistes.wav    les quatre ensemble, WAV PCM 16 bits à 8 canaux :
                  voix G/D, batterie G/D, basse G/D, reste G/D

Si pistes.wav est déjà là et plus récent que le morceau, Demucs n'est pas relancé.
Les fichiers de separer_voix.py (vocals.wav, no_vocals.wav, stems.wav) ne sont pas touchés.

Sortie standard : seulement le chemin complet de pistes.wav, sur une ligne.
Sortie d'erreur : la progression, puis un message court en cas d'échec.
Code de sortie : 0 si tout va bien, 1 sinon.
"""
import contextlib
import os
import shutil
import sys
import tempfile
import wave
from pathlib import Path

ICI = Path(__file__).resolve().parent
CACHE = ICI / ".cache"
TEMPORAIRE = CACHE / "tmp"
SORTIE = ICI.parent / "audio" / "stems"

# (fichier final, fichier produit par Demucs), dans l'ordre des canaux de pistes.wav.
PISTES = (("vocals_4.wav", "vocals.wav"), ("drums.wav", "drums.wav"),
          ("bass.wav", "bass.wav"), ("other.wav", "other.wav"))


def a_jour(fichier, morceau):
    return fichier.is_file() and fichier.stat().st_mtime > morceau.stat().st_mtime


def separer(morceau, dossier):
    # Le modèle et les fichiers temporaires restent dans le dossier du projet.
    TEMPORAIRE.mkdir(parents=True, exist_ok=True)
    os.environ["HF_HOME"] = str(CACHE / "huggingface")
    os.environ["TORCH_HOME"] = str(CACHE / "torch")
    os.environ["TEMP"] = os.environ["TMP"] = str(TEMPORAIRE)
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

    # Imports ici et non en haut : ils sont lents et inutiles si le résultat existe déjà.
    # truststore : certificats de Windows, nécessaires quand Norton inspecte le HTTPS.
    import truststore

    truststore.inject_into_ssl()
    from demucs.separate import main as demucs

    with tempfile.TemporaryDirectory(dir=TEMPORAIRE) as travail:
        try:
            # clamp : par défaut, Demucs baisse séparément chaque piste trop forte,
            # ce qui fausse l'équilibre quand on les remélange.
            demucs(["-n", "htdemucs", "--clip-mode", "clamp", "-o", travail,
                    "--filename", "{stem}.{ext}", str(morceau)])
        except (Exception, SystemExit) as erreur:
            print(f"\nDétail : {erreur}", file=sys.stderr)
            raise RuntimeError("Demucs n'a pas pu lire ou séparer ce fichier (détail plus haut)") from erreur
        produits = Path(travail) / "htdemucs"
        if not all((produits / source).is_file() for _, source in PISTES):
            raise RuntimeError("Demucs n'a pas pu lire ou séparer ce fichier")
        for final, source in PISTES:
            shutil.move(produits / source, dossier / final)


def lire_stereo(chemin):
    import numpy as np

    with wave.open(str(chemin), "rb") as w:
        if (w.getnchannels(), w.getsampwidth()) != (2, 2):
            raise RuntimeError(f"{chemin.name} n'est pas un WAV stéréo 16 bits")
        return w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2)


def assembler(sources, resultat):
    import numpy as np

    lus = [lire_stereo(s) for s in sources]
    if len({(frequence, len(son)) for frequence, son in lus}) != 1:
        raise RuntimeError("les 4 pistes n'ont pas le même format")
    descripteur, provisoire = tempfile.mkstemp(suffix=".tmp", dir=resultat.parent)
    try:
        with os.fdopen(descripteur, "wb") as fichier, wave.open(fichier, "wb") as w:
            w.setnchannels(2 * len(lus))
            w.setsampwidth(2)
            w.setframerate(lus[0][0])
            w.writeframes(np.hstack([son for _, son in lus]).tobytes())
        os.replace(provisoire, resultat)
    except BaseException:
        Path(provisoire).unlink(missing_ok=True)
        raise


def traiter(arguments):
    if len(arguments) != 1:
        raise RuntimeError("utilisation : separer_pistes.py MORCEAU.wav")
    morceau = Path(arguments[0]).resolve()
    if not morceau.is_file():
        raise RuntimeError(f"fichier introuvable : {morceau}")
    dossier = SORTIE / morceau.stem
    resultat = dossier / "pistes.wav"
    str(resultat).encode("mbcs")  # refuse tout de suite un nom que LabVIEW ne pourrait pas lire
    if not a_jour(resultat, morceau):
        sources = [dossier / final for final, _ in PISTES]
        dossier_cree = not dossier.exists()
        dossier.mkdir(parents=True, exist_ok=True)
        try:
            if not all(a_jour(s, morceau) for s in sources):
                separer(morceau, dossier)
            assembler(sources, resultat)
        except BaseException:
            if dossier_cree:
                with contextlib.suppress(OSError):
                    dossier.rmdir()  # ne retire le dossier que s'il est vide
            raise
    return resultat


def main():
    # System Exec de LabVIEW lit la page de codes ANSI de Windows.
    sys.stdout.reconfigure(encoding="mbcs")
    sys.stderr.reconfigure(encoding="mbcs", errors="replace")
    try:
        with contextlib.redirect_stdout(sys.stderr):
            resultat = traiter(sys.argv[1:])
        print(resultat, flush=True)
        return 0
    except UnicodeEncodeError:
        message = "le nom du morceau contient un caractère que LabVIEW ne peut pas lire"
    except Exception as erreur:
        message = " ".join(str(erreur).split()) or type(erreur).__name__
    print(f"\nECHEC : {message}", file=sys.stderr, flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())

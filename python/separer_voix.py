"""Sépare un morceau en voix et musique avec Demucs, pour LabVIEW.

Utilisation :
    python separer_voix.py MORCEAU.wav

Résultat, dans Test/audio/stems/<nom du morceau>/ :
    vocals.wav     la voix
    no_vocals.wav  la musique sans la voix
    stems.wav      les deux ensemble, WAV PCM 16 bits à 4 canaux :
                   voix gauche, voix droite, musique gauche, musique droite

Si stems.wav est déjà là et plus récent que le morceau, Demucs n'est pas relancé.

Sortie standard : seulement le chemin complet de stems.wav, sur une ligne.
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


def a_jour(fichier, morceau):
    return fichier.is_file() and fichier.stat().st_mtime > morceau.stat().st_mtime


def separer(morceau, voix, musique):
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
            demucs(["--two-stems", "vocals", "-n", "htdemucs", "-o", travail,
                    "--filename", "{stem}.{ext}", str(morceau)])
        except (Exception, SystemExit) as erreur:
            print(f"\nDétail : {erreur}", file=sys.stderr)
            raise RuntimeError("Demucs n'a pas pu lire ou séparer ce fichier (détail plus haut)") from erreur
        for final in (voix, musique):
            produit = Path(travail) / "htdemucs" / final.name
            if not produit.is_file():
                raise RuntimeError("Demucs n'a pas pu lire ou séparer ce fichier")
        for final in (voix, musique):
            shutil.move(Path(travail) / "htdemucs" / final.name, final)


def lire_stereo(chemin):
    import numpy as np

    with wave.open(str(chemin), "rb") as w:
        if (w.getnchannels(), w.getsampwidth()) != (2, 2):
            raise RuntimeError(f"{chemin.name} n'est pas un WAV stéréo 16 bits")
        return w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2)


def assembler(voix, musique, stems):
    import numpy as np

    frequence, v = lire_stereo(voix)
    autre, m = lire_stereo(musique)
    if frequence != autre or len(v) != len(m):
        raise RuntimeError("vocals.wav et no_vocals.wav n'ont pas le même format")
    descripteur, provisoire = tempfile.mkstemp(suffix=".tmp", dir=stems.parent)
    try:
        with os.fdopen(descripteur, "wb") as fichier, wave.open(fichier, "wb") as w:
            w.setnchannels(4)
            w.setsampwidth(2)
            w.setframerate(frequence)
            w.writeframes(np.hstack((v, m)).tobytes())
        os.replace(provisoire, stems)
    except BaseException:
        Path(provisoire).unlink(missing_ok=True)
        raise


def traiter(arguments):
    if len(arguments) != 1:
        raise RuntimeError("utilisation : separer_voix.py MORCEAU.wav")
    morceau = Path(arguments[0]).resolve()
    if not morceau.is_file():
        raise RuntimeError(f"fichier introuvable : {morceau}")
    dossier = SORTIE / morceau.stem
    voix, musique, stems = (dossier / n for n in ("vocals.wav", "no_vocals.wav", "stems.wav"))
    str(stems).encode("mbcs")  # refuse tout de suite un nom que LabVIEW ne pourrait pas lire
    if not a_jour(stems, morceau):
        dossier_cree = not dossier.exists()
        dossier.mkdir(parents=True, exist_ok=True)
        try:
            if not (a_jour(voix, morceau) and a_jour(musique, morceau)):
                separer(morceau, voix, musique)
            assembler(voix, musique, stems)
        except BaseException:
            if dossier_cree:
                with contextlib.suppress(OSError):
                    dossier.rmdir()  # ne retire le dossier que s'il est vide
            raise
    return stems


def main():
    # System Exec de LabVIEW lit la page de codes ANSI de Windows.
    sys.stdout.reconfigure(encoding="mbcs")
    sys.stderr.reconfigure(encoding="mbcs", errors="replace")
    try:
        with contextlib.redirect_stdout(sys.stderr):
            stems = traiter(sys.argv[1:])
        print(stems, flush=True)
        return 0
    except UnicodeEncodeError:
        message = "le nom du morceau contient un caractère que LabVIEW ne peut pas lire"
    except Exception as erreur:
        message = " ".join(str(erreur).split()) or type(erreur).__name__
    print(f"\nECHEC : {message}", file=sys.stderr, flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())

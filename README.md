# Séparateur de pistes LabVIEW

Application LabVIEW qui sépare une chanson en 4 pistes (voix, batterie, basse, reste) et les joue ensemble. Chaque piste a son volume et son bouton muet. Il y a aussi une barre de position, une lecture en boucle entre deux instants et un arrêt automatique à la fin.

La séparation est faite par [Demucs](https://pypi.org/project/demucs/) (modèle `htdemucs`), lancé par LabVIEW dans un script Python.

![Interface de l'application : choix du fichier, boutons de lecture, volumes et muets des 4 pistes, position et boucle](docs/interface.png)

## L'écran

| Élément | Rôle |
| --- | --- |
| **File Path** | Le fichier WAV à séparer |
| **Load Button** (« Open ») | Charge le morceau et lance la séparation si elle n'existe pas encore |
| **Play**, **Pause**, **Stop** | Commandent la lecture |
| **Quit Button** (« Cancel ») | Ferme l'application |
| **Player State** | État actuel, par exemple `READY` quand le morceau est prêt |
| **Voice, Drums, Bass, Other Gain** | Volume de chaque piste, de 0 à 1 |
| **Voice, Drums, Bass, Other Mute** | Coupe la piste |
| **Position (s)**, **Duration (s)** | Position dans le morceau et durée totale, en secondes |
| **Loop**, **Loop Start (s)**, **Loop End (s)** | Répète le passage entre les deux instants choisis |

Exemples : pour travailler une ligne de basse, couper **Bass** et jouer par-dessus le reste, ou couper les trois autres pistes pour n'entendre qu'elle. La boucle sert à répéter un passage difficile.

## Comment ça marche

1. `Main.vi` passe le chemin du morceau à `Separate Stems.vi`.
2. Celui-ci lance `separer_pistes.py`, qui fait travailler Demucs et écrit un seul fichier à 8 canaux, `pistes.wav`.
3. `Main.vi` lit ce fichier, et `Mix Stems.vi` mélange les 4 pistes selon les volumes et les muets.

## Prérequis

- Windows 64 bits
- LabVIEW 2026 Q3 64 bits
- Python 3.15 (versions installées avec Python 3.15.2)
- Internet pour l'installation et la première séparation (le modèle, environ 84 Mo, est alors téléchargé)

Aucune carte graphique n'est nécessaire : PyTorch est installé en version processeur (CPU). Il n'y a pas de ffmpeg à installer pour les WAV.

## Installation

Le dépôt doit être placé dans `C:\dev\labview\Test` (voir « Limites »). Dans PowerShell, depuis ce dossier :

```powershell
py -3.15 -m venv python\.venv-demucs
.\python\.venv-demucs\Scripts\python.exe -m pip install -r python\requirements-demucs.txt
```

## Utilisation

1. Ouvrir `Untitled Project 1.lvproj`, puis `Main.vi`, et lancer le VI.
2. Choisir un fichier WAV dans **File Path**.
3. Cliquer sur **Load Button** (« Open »). La première séparation d'une chanson prend un peu moins d'une minute pour 2 min 30 de musique sur le PC de développement. Ensuite, le résultat est réutilisé tout de suite.
4. Cliquer sur **Play**, puis régler le volume et le muet de chaque piste.

Les pistes sont enregistrées dans `audio\stems\<nom du morceau>\`.

Le script peut aussi être lancé seul :

```powershell
.\python\.venv-demucs\Scripts\python.exe .\python\separer_pistes.py "C:\chemin\vers\morceau.wav"
```

## Contenu

| Fichier | Rôle |
| --- | --- |
| `Main.vi` | Interface et machine à états (attente, séparation, prêt, lecture, pause, erreur) |
| `Separate Stems.vi` | Lance `separer_pistes.py` avec System Exec et récupère le chemin de `pistes.wav` |
| `Mix Stems.vi` | Mélange les 4 pistes selon les volumes et les muets |
| `controls\` | Définitions de types (états, commandes, données de l'interface) |
| `python\separer_pistes.py` | Sépare en 4 pistes et écrit `pistes.wav`, un WAV 16 bits à 8 canaux : voix, batterie, basse, reste (gauche/droite) |
| `python\separer_voix.py` | Ancienne séparation en 2 pistes, voix et musique (`stems.wav`, 4 canaux) |
| `docs\` | Capture d'écran de ce README |
| `versions\` | Anciennes versions de l'application |

Les scripts de séparation écrivent sur la sortie standard uniquement le chemin du fichier produit. Leur code de sortie est 0 si tout va bien et 1 en cas d'erreur.

## Limites

- L'application ne lit que les fichiers WAV.
- Appuyer sur **Stop** avant de charger une autre chanson.
- Les boutons ne répondent pas pendant la séparation.
- Le chemin `C:\dev\labview\Test` est écrit en dur dans `Separate Stems.vi`. Il faut mettre le dépôt à cet endroit, ou changer la constante dans ce VI.
- Le résultat dépend du nom du fichier : deux morceaux du même nom partagent le même dossier.
- Le dossier `documentation\` du modèle LabVIEW d'origine n'est pas inclus : le projet peut donc signaler ces fichiers comme manquants, sans effet sur l'application.

## Fichiers audio

Les chansons et les pistes séparées ne sont pas incluses dans ce dépôt, à cause du droit d'auteur.

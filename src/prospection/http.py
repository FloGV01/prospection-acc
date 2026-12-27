"""Requêtes sur les sources publiques, avec cache sur disque et reprise après erreur."""
import hashlib
import http.client
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ESSAIS = 3
AGENT = "prospection-acc"


class SourceIndisponible(RuntimeError):
    """Une source publique ne répond pas. Le message contient son adresse."""


def lire(url: str, attente_s: float = 0.0, corps: bytes | None = None, entetes: dict | None = None) -> bytes:
    for essai in range(ESSAIS):
        time.sleep(attente_s if essai == 0 else essai * 0.5)
        try:
            requete = urllib.request.Request(url, data=corps, headers={"User-Agent": AGENT} | (entetes or {}))
            with urllib.request.urlopen(requete, timeout=60) as reponse:
                return reponse.read()
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError) as erreur:
            derniere = erreur
    raise SourceIndisponible(f"Source indisponible après {ESSAIS} essais : {url} ({derniere})")


def ecrire(dest: Path, contenu: bytes) -> None:
    """Écrit d'abord un fichier .part : une coupure ne laisse jamais un fichier à moitié écrit."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    partiel = dest.with_name(dest.name + ".part")
    partiel.write_bytes(contenu)
    partiel.replace(dest)


def get_json(url: str, cache: Path, attente_s: float = 0.0):
    """Renvoie la réponse JSON de url, lue dans le dossier cache si elle y est déjà."""
    fichier = cache / f"{hashlib.sha1(url.encode()).hexdigest()}.json"
    if fichier.exists():
        return json.loads(fichier.read_bytes())
    contenu = lire(url, attente_s)
    try:
        donnees = json.loads(contenu)
    except json.JSONDecodeError as erreur:
        raise SourceIndisponible(f"Réponse illisible : {url}") from erreur
    ecrire(fichier, contenu)
    return donnees


def envoyer_fichier(url: str, champs: dict[str, str], contenu: bytes, cache: Path) -> str:
    """Envoie un fichier CSV (POST multipart) et renvoie la réponse texte, gardée en cache."""
    cle = hashlib.sha1(url.encode() + json.dumps(champs, sort_keys=True).encode() + contenu).hexdigest()
    fichier = cache / f"{cle}.csv"
    if not fichier.exists():
        separateur = "prospection-acc-" + cle
        corps = b"".join(
            f'--{separateur}\r\nContent-Disposition: form-data; name="{nom}"\r\n\r\n{valeur}\r\n'.encode()
            for nom, valeur in champs.items())
        corps += (f'--{separateur}\r\nContent-Disposition: form-data; name="data"; filename="data.csv"\r\n'
                  "Content-Type: text/csv\r\n\r\n").encode() + contenu + f"\r\n--{separateur}--\r\n".encode()
        entetes = {"Content-Type": f"multipart/form-data; boundary={separateur}"}
        ecrire(fichier, lire(url, corps=corps, entetes=entetes))
    return fichier.read_text(encoding="utf-8")


def telecharger(url: str, dest: Path) -> Path:
    """Télécharge url dans dest, sauf si le fichier existe déjà."""
    if not dest.exists():
        ecrire(dest, lire(url))
    return dest

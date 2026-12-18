#!/usr/bin/env python3
"""Aktualisiert den Projekt-Abschnitt der README anhand der GitHub-API.

Ersetzt alles zwischen <!-- PROJECTS:START --> und <!-- PROJECTS:END -->.
Nutzt nur die Standardbibliothek. Ein Token (GITHUB_TOKEN) ist optional,
erhöht aber das Rate-Limit.
"""

import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

USER = "TheCraftedTech"
README = Path(__file__).resolve().parent.parent / "README.md"

MAX_PROJECTS = 6

# Repos, die nicht in der Liste auftauchen sollen.
EXCLUDE = {
    "thecraftedtech",  # dieses Profil-Repo
    "thecraftedtech.github.io",  # die Website
    "website-test",
}

# Manuelle Beschreibungen, falls die GitHub-Beschreibung fehlt oder unpassend ist.
DESCRIPTION_OVERRIDES = {
    "opencue": "Open-Source-DMX-Lichtsteuerpult mit 3D-Bühnensimulation, Cues, Effekten und Tablet-Fernsteuerung.",
    "minecraft-server-utilities": "Kostenlose Browser-Tools für Minecraft-Java-Server: server.properties-Editor, MOTD-Generator, Server-Icon und Farbcodes.",
    "HomeTV": "Live-TV auf dem Amazon Fire TV, direkt von der FRITZ!Box gestreamt.",
}

# Schönere Anzeigenamen (Standard: Repo-Name).
DISPLAY_NAMES = {
    "opencue": "OpenCue",
}

MONATE = [
    "Jan", "Feb", "Mär", "Apr", "Mai", "Jun",
    "Jul", "Aug", "Sep", "Okt", "Nov", "Dez",
]


def api(path):
    """GET auf die GitHub-API; gibt None bei 404 zurück."""
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "readme-updater"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return None
        raise


def datum(iso):
    d = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")
    return f"{d.day}. {MONATE[d.month - 1]} {d.year}"


def cell(text):
    """Macht Text tabellentauglich."""
    return " ".join(text.split()).replace("|", "\\|")


def build_table():
    repos = api(f"/users/{USER}/repos?per_page=100&sort=pushed&type=owner") or []
    repos = [
        r for r in repos
        if not r["fork"]
        and not r["archived"]
        and r["name"].lower() not in EXCLUDE
        and (r["description"] or r["name"] in DESCRIPTION_OVERRIDES)
    ][:MAX_PROJECTS]

    if not repos:
        return "_Aktuell keine Projekte gefunden._"

    rows = ["| Projekt | Beschreibung | Sprache | Zuletzt aktiv |", "| :-- | :-- | :-- | :-- |"]
    for r in repos:
        link = r["homepage"] or r["html_url"]
        name = f"**[{cell(DISPLAY_NAMES.get(r['name'], r['name']))}]({link})**"
        release = api(f"/repos/{USER}/{r['name']}/releases/latest")
        if release:
            name += f" `{release['tag_name']}`"
        desc = DESCRIPTION_OVERRIDES.get(r["name"]) or r["description"]
        rows.append(
            f"| {name} | {cell(desc)} | {r['language'] or '–'} | {datum(r['pushed_at'])} |"
        )
    return "\n".join(rows)


def main():
    text = README.read_text(encoding="utf-8")
    pattern = re.compile(r"(<!-- PROJECTS:START -->).*?(<!-- PROJECTS:END -->)", re.DOTALL)
    if not pattern.search(text):
        raise SystemExit("Marker <!-- PROJECTS:START/END --> in README.md nicht gefunden.")
    new = pattern.sub(lambda m: f"{m.group(1)}\n{build_table()}\n{m.group(2)}", text)
    if new != text:
        README.write_text(new, encoding="utf-8", newline="\n")
        print("README aktualisiert.")
    else:
        print("Keine Änderungen.")


if __name__ == "__main__":
    main()

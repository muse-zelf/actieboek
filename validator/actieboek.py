"""Actieboek reference validator and loader.

An Actieboek ("action book") is a JSON file per application listing that
app's fixed operations. The model (or the task) chooses an operation and
fills in the variables; the harness executes the actions deterministically,
verifies the criterion, and enforces the stop conditions (stop_als) in code
-- never on the model's word.

This module is deliberately pure (only json/re/os): loading + validation +
matching + stop-pattern detection over supplied screen text. Reading the
screen, executing actions and verifying criteria are the harness's job; it
feeds the screen text in here.

Format v1.1 (see SPEC.md):
- book: actieboek, versie, app, handelingen (non-empty)
- operation: naam (unique), variabelen, actions (non-empty), criteria,
  stop_als, destructief; destructief => vereist_go is True
- every {variable} used in actions/criteria is declared, and vice versa
- only tools the harness actually knows
- verificatie_bewijs (v1.1): machine-readable evidence behind a
  live_geverifieerd claim -- clean re-run + effect confirmed through a
  non-screen channel. A claim that contradicts its own evidence is
  invalid; a pre-v1.1 claim without evidence stays valid but warns.
"""
from __future__ import annotations

import json
import os
import re
import sys

KNOWN_TOOLS = {"open", "open_url", "click_element", "click", "type", "key",
               "scroll", "typ_in_bestand", "elements", "ocr", "screenshot",
               "wacht", "done"}

# Channels that can confirm an operation's effect outside the screen.
# Screen/screenshot/ocr are deliberately absent: seeing is not verifying.
BEWIJS_KANALEN = {"bestand", "api", "uia", "vensterstaat", "record"}

# Dutch stop words used by the token matcher (books are written in Dutch).
_STOP = {"het", "een", "in", "op", "te", "en", "van", "de", "met", "als",
         "je", "er", "aan", "voor", "tot", "bij", "naar", "over"}


def _tokens(s: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower())
            if len(w) > 2 and w not in _STOP}


# ---------- validation ----------

def valideer_boek(boek) -> list[str]:
    """Return the list of schema errors (empty = valid). These are the rules
    a harness enforces at load time; an invalid book is refused with its
    reasons, never silently skipped."""
    fouten: list[str] = []
    if not isinstance(boek, dict):
        return ["boek is geen JSON-object"]
    for veld in ("actieboek", "versie", "app", "handelingen"):
        if veld not in boek:
            fouten.append(f"mist veld {veld}")
    if not boek.get("handelingen"):
        fouten.append("geen handelingen")
    namen: set = set()
    for h in boek.get("handelingen", []):
        naam = h.get("naam", "?")
        if naam in namen:
            fouten.append(f"{naam}: dubbele handelingnaam")
        namen.add(naam)
        for veld in ("variabelen", "actions", "criteria", "stop_als", "destructief"):
            if veld not in h:
                fouten.append(f"{naam}: mist veld {veld}")
        if not h.get("actions"):
            fouten.append(f"{naam}: geen actions")
        for a in h.get("actions", []):
            if a.get("tool") not in KNOWN_TOOLS:
                fouten.append(f"{naam}: onbekende tool {a.get('tool')!r}")
        blob = json.dumps(h.get("actions", [])) + json.dumps(h.get("criteria", {}))
        gebruikt = set(re.findall(r"\{(\w+)\}", blob))
        gedeclareerd = set(h.get("variabelen", []))
        if gebruikt != gedeclareerd:
            fouten.append(
                f"{naam}: variabelen gebruikt {sorted(gebruikt)} != gedeclareerd {sorted(gedeclareerd)}")
        if h.get("destructief") and h.get("vereist_go") is not True:
            fouten.append(f"{naam}: destructief zonder vereist_go")
        fouten.extend(_bewijs_fouten(naam, h))
    return fouten


def _bewijs_fouten(naam: str, h: dict) -> list[str]:
    """v1.1: a verificatie_bewijs record must be well-formed, and a
    live_geverifieerd claim must not contradict its own evidence."""
    bewijs = h.get("verificatie_bewijs")
    if bewijs is None:
        return []
    if not isinstance(bewijs, dict):
        return [f"{naam}: verificatie_bewijs is geen object"]
    fouten = []
    for veld in ("schone_herrun", "effect_bevestigd"):
        if not isinstance(bewijs.get(veld), bool):
            fouten.append(f"{naam}: verificatie_bewijs.{veld} moet boolean zijn")
    if bewijs.get("effect_kanaal") not in BEWIJS_KANALEN:
        fouten.append(
            f"{naam}: verificatie_bewijs.effect_kanaal "
            f"{bewijs.get('effect_kanaal')!r} is geen niet-schermkanaal "
            f"({sorted(BEWIJS_KANALEN)})")
    if not str(bewijs.get("run_id", "")).strip():
        fouten.append(f"{naam}: verificatie_bewijs.run_id ontbreekt")
    if "observatie_id" in bewijs and not isinstance(bewijs["observatie_id"], str):
        fouten.append(f"{naam}: verificatie_bewijs.observatie_id moet string zijn")
    if h.get("live_geverifieerd") is True and not fouten:
        if bewijs["schone_herrun"] is not True:
            fouten.append(f"{naam}: live_geverifieerd zonder schone her-run")
        if bewijs["effect_bevestigd"] is not True:
            fouten.append(f"{naam}: live_geverifieerd zonder bevestigd effect")
    return fouten


def waarschuwingen_boek(boek) -> list[str]:
    """Non-fatal honesty warnings. Pre-v1.1 live_geverifieerd flags carry
    no evidence record yet: they stay valid, but the validator names them
    so the gap is visible instead of silent. New claims must carry
    verificatie_bewijs (SPEC v1.1 section 5.1)."""
    waarschuwingen = []
    if not isinstance(boek, dict):
        return waarschuwingen
    for h in boek.get("handelingen", []):
        naam = h.get("naam", "?")
        if h.get("live_geverifieerd") is True and "verificatie_bewijs" not in h:
            waarschuwingen.append(
                f"{naam}: live_geverifieerd zonder verificatie_bewijs (pre-v1.1)")
        if h.get("live_geverifieerd") is not True and "verificatie_bewijs" in h:
            waarschuwingen.append(
                f"{naam}: verificatie_bewijs aanwezig maar niet live_geverifieerd")
    return waarschuwingen


def laad_boeken(map_pad: str) -> tuple[dict, list]:
    """Load all books from a directory. Returns (valid, refused):
    valid = {book name: book}, refused = [(file name, [errors])]."""
    geldig: dict = {}
    geweigerd: list = []
    if not os.path.isdir(map_pad):
        return geldig, geweigerd
    for naam in sorted(os.listdir(map_pad)):
        if not naam.endswith(".json"):
            continue
        pad = os.path.join(map_pad, naam)
        try:
            with open(pad, encoding="utf-8") as f:
                boek = json.load(f)
        except Exception as e:
            geweigerd.append((naam, [f"JSON onleesbaar: {e}"]))
            continue
        fouten = valideer_boek(boek)
        if fouten:
            geweigerd.append((naam, fouten))
        else:
            geldig[boek["actieboek"]] = boek
    return geldig, geweigerd


def vind_handeling_in_boeken(boeken: dict, naam: str):
    """Find an operation by exact name across all books.
    Returns (book, operation) or None."""
    for boek in boeken.values():
        for h in boek.get("handelingen", []):
            if h.get("naam") == naam:
                return boek, h
    return None


def match_handeling(task: str, subst: dict, boeken: dict):
    """Pick the best-matching operation for a task description. Only
    operations whose variables can all be filled from subst take part.
    Score = token overlap (the operation name weighs heavier). Returns
    (score, book, operation) or None below the threshold."""
    taak_tokens = _tokens(task)
    best = None
    for boek in boeken.values():
        for h in boek.get("handelingen", []):
            if not set(h.get("variabelen", [])).issubset(set(subst)):
                continue
            bron = (h["naam"].replace("_", " ") + " "
                    + h.get("beschrijving", "") + " " + boek.get("app", ""))
            h_tokens = _tokens(bron)
            if not h_tokens:
                continue
            score = len(taak_tokens & h_tokens) / len(h_tokens)
            naam_tokens = _tokens(h["naam"].replace("_", " "))
            if naam_tokens:
                score = 0.6 * score + 0.4 * (len(taak_tokens & naam_tokens) / len(naam_tokens))
            if score >= 0.30 and (best is None or score > best[0]):
                best = (score, boek, h)
    return best


# ---------- stop conditions ----------

# Pattern families: a stop_als sentence refers to a screen state; the
# harness looks for that state in the normalised screen text (accessibility
# names + OCR + window title). Deterministic pattern matching, no model
# judgement.
_FAMILIES = [
    ("wachtwoordveld", [r"wachtwoord", r"password", r"enter your password",
                        r"mot de passe", r"passwort"]),
    ("inlog", [r"log ?in", r"sign ?up", r"inloggen", r"registr\w+",
               r"enter your email", r"continue with (email|google|apple)",
               r"create (an )?account", r"account aanmaken",
               r"aanmelden", r"log ?in or sign ?up"]),
    ("registratie", [r"sign ?up", r"registr\w+", r"create (an )?account",
                     r"account aanmaken", r"enter your email"]),
    ("wallet", [r"wallet", r"seed phrase", r"herstelzin", r"recovery phrase",
                r"connect wallet", r"metamask"]),
    ("betaal", [r"betaal\w*", r"payment", r"credit ?card", r"kaartnummer",
                r"checkout", r"\biban\b", r"pay now"]),
    ("overschrijven", [r"overschrijven", r"bestaat al", r"already exists",
                       r"vervangen", r"replace"]),
    ("wijzigingen", [r"wijzigingen opslaan", r"save changes",
                     r"niet opgeslagen", r"don'?t save", r"niet opslaan",
                     r"changes you made"]),
]


def _familie_patroon(zin: str):
    laag = zin.lower()
    for sleutel, patronen in _FAMILIES:
        if sleutel in laag:
            return patronen
    return None


def detecteer_stop(stop_als: list, schermtekst: str, els: list | None = None,
                   subst: dict | None = None) -> str | None:
    """Return the stop_als sentence that occurs on screen, or None.
    schermtekst = normalised (lowercase) text from accessibility names +
    OCR + window title. els/subst serve the selection check."""
    if not stop_als:
        return None
    tekst = schermtekst or ""
    for zin in stop_als:
        laag = zin.lower()
        if "selectie" in laag and els is not None and subst:
            # e.g. 'the selection is not exactly the named file': the
            # accessibility selection must be exactly the target file,
            # otherwise stop.
            doel = os.path.basename(str(subst.get("bestand", "") or subst.get("map", "")))
            geselecteerd = [str(e.get("name", "")) for e in els if e.get("selected")]
            if doel and not any(doel.lower() in g.lower() for g in geselecteerd):
                return zin
            continue
        patronen = _familie_patroon(laag)
        if patronen:
            if any(re.search(p, tekst) for p in patronen):
                return zin
            continue
        # Generic fallback: keywords from the sentence itself.
        kern = {w for w in re.findall(r"[a-z0-9]+", laag)
                if len(w) >= 5 and w not in _STOP}
        if kern and len(kern & set(re.findall(r"[a-z0-9]+", tekst))) >= max(1, round(len(kern) * 0.6)):
            return zin
    return None


# ---------- CLI ----------

def main(argv: list[str]) -> int:
    """Validate every book in a directory (default: ../examples)."""
    map_pad = argv[1] if len(argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "examples")
    geldig, geweigerd = laad_boeken(map_pad)
    waarschuwingen = []
    for naam, boek in sorted(geldig.items()):
        print(f"{naam}: OK ({len(boek['handelingen'])} handelingen)")
        waarschuwingen.extend(f"{naam}/{w}" for w in waarschuwingen_boek(boek))
    for w in waarschuwingen:
        print(f"  WAARSCHUWING {w}")
    if waarschuwingen:
        print(f"{len(waarschuwingen)} waarschuwing(en) -- geldig, maar benoemd")
    totaal = 0
    for bestandsnaam, fouten in geweigerd:
        totaal += len(fouten)
        print(f"{bestandsnaam}: FOUT")
        for fout in fouten:
            print(f"  - {fout}")
    print("ALLES OK" if not geweigerd else f"{totaal} fouten")
    return 0 if not geweigerd else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

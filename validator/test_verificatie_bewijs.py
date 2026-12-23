"""Tests for SPEC v1.1 verificatie_bewijs in the reference validator.
Run: python3 test_verificatie_bewijs.py  (exit 0 = all green)"""
import copy
import sys

from actieboek import valideer_boek, waarschuwingen_boek

BASIS = {
    "actieboek": "testboek", "versie": "0.1", "app": "Test",
    "handelingen": [{
        "naam": "schrijf", "variabelen": ["bestand", "tekst"],
        "actions": [{"tool": "typ_in_bestand",
                     "args": {"bestand": "{bestand}", "tekst": "{tekst}"}}],
        "criteria": {"bestand": "{bestand}", "bevat": "{tekst}"},
        "stop_als": [], "destructief": False,
    }],
}
GOED_BEWIJS = {"schone_herrun": True, "effect_kanaal": "bestand",
               "effect_bevestigd": True, "run_id": "run-2026-12-23-001",
               "observatie_id": "abc123"}


def boek(**handeling_extra):
    b = copy.deepcopy(BASIS)
    b["handelingen"][0].update(handeling_extra)
    return b


TESTS = [
    ("v1.0-boek zonder vlag blijft geldig, geen waarschuwing",
     lambda: valideer_boek(boek()) == [] and waarschuwingen_boek(boek()) == []),
    ("pre-v1.1 vlag zonder bewijs: geldig + waarschuwing",
     lambda: valideer_boek(boek(live_geverifieerd=True)) == []
     and len(waarschuwingen_boek(boek(live_geverifieerd=True))) == 1),
    ("v1.1 vlag met goed bewijs: geldig, geen waarschuwing",
     lambda: valideer_boek(boek(live_geverifieerd=True,
                                 verificatie_bewijs=GOED_BEWIJS)) == []
     and waarschuwingen_boek(boek(live_geverifieerd=True,
                                   verificatie_bewijs=GOED_BEWIJS)) == []),
    ("schermkanaal als bewijs wordt geweigerd",
     lambda: valideer_boek(boek(live_geverifieerd=True, verificatie_bewijs={
         **GOED_BEWIJS, "effect_kanaal": "screenshot"})) != []),
    ("ocr als bewijskanaal wordt geweigerd",
     lambda: valideer_boek(boek(live_geverifieerd=True, verificatie_bewijs={
         **GOED_BEWIJS, "effect_kanaal": "ocr"})) != []),
    ("vlag zonder schone her-run is ongeldig",
     lambda: valideer_boek(boek(live_geverifieerd=True, verificatie_bewijs={
         **GOED_BEWIJS, "schone_herrun": False})) != []),
    ("vlag zonder bevestigd effect is ongeldig",
     lambda: valideer_boek(boek(live_geverifieerd=True, verificatie_bewijs={
         **GOED_BEWIJS, "effect_bevestigd": False})) != []),
    ("bewijs zonder run_id is ongeldig",
     lambda: valideer_boek(boek(live_geverifieerd=True, verificatie_bewijs={
         k: v for k, v in GOED_BEWIJS.items() if k != "run_id"})) != []),
    ("bewijs dat geen object is, is ongeldig",
     lambda: valideer_boek(boek(verificatie_bewijs="ja hoor")) != []),
    ("bewijs zonder vlag: geldig + waarschuwing",
     lambda: valideer_boek(boek(verificatie_bewijs=GOED_BEWIJS)) == []
     and len(waarschuwingen_boek(boek(verificatie_bewijs=GOED_BEWIJS))) == 1),
]

if __name__ == "__main__":
    mislukt = 0
    for naam, test in TESTS:
        ok = bool(test())
        print(f"{'✔' if ok else '✗'} {naam}")
        mislukt += 0 if ok else 1
    print(f"{len(TESTS) - mislukt}/{len(TESTS)} groen")
    sys.exit(1 if mislukt else 0)

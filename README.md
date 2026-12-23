# Actieboek — an action-book format for computer-use agents

**Actieboek** ("action book") is a small, open JSON format that gives a
computer-use agent a *score* to play from instead of letting it improvise
with the mouse.

For every application there is one **book**: a fixed list of the operations
that app supports. The model only chooses *which operation* to run and fills
in the variables. The harness then executes the actions deterministically,
verifies the operation's criterion against the real system state, and stops
the run at the book's stop conditions — enforced in code, never on the
model's word.

```
app ──► book (JSON) ──► operations ──► actions + variables
                              │
                              ├──► criterion      (how success is verified)
                              ├──► stop conditions (when the run must end)
                              └──► destructive gate (human go required)
```

## Why

Free-form computer-use agents spend most of their steps guessing: where is
the button, did that click work, what do I do at this login wall? In real
runs we saw the same pattern over and over: the one deterministic step we
hard-coded worked 100%, and everything the model improvised afterwards
wandered off. Most real applications have a *fixed, finite* set of useful
operations. Writing those down once — as a book — turns an unreliable
guessing game into a repeatable, verifiable procedure:

- **Deterministic execution** — the harness runs the recorded actions, not
  fresh model guesses.
- **Verification, not trust** — an operation only counts as done when its
  criterion checks out against the file system, the window state or the
  loaded page. A model's "done" claim is never proof.
- **Stop conditions are safety rails** — a login wall, a password field, a
  wallet-signing prompt or an overwrite dialog ends the run immediately,
  with a report. The agent does not "try something" past that point.
- **A human gate for destructive operations** — anything destructive is
  marked in the book and cannot run without an explicit, per-task human
  approval.

## A small example

From [`examples/kladblok.json`](examples/kladblok.json) (Windows Notepad) —
write text into a file and save it:

```json
{
  "naam": "schrijf_in_bestand",
  "beschrijving": "Open een tekstbestand, typ tekst in het tekstvlak en sla op.",
  "variabelen": ["bestand", "tekst"],
  "actions": [
    {"tool": "open",          "args": {"target": "{bestand}"}},
    {"tool": "click_element", "args": {"name": "Teksteditor", "typeable": true}},
    {"tool": "type",          "args": {"text": "{tekst}"}},
    {"tool": "key",           "args": {"combo": "ctrl+s"}}
  ],
  "criteria": {"bestand": "{bestand}", "bevat": "{tekst}"},
  "stop_als": [],
  "destructief": false
}
```

The full format is specified in [SPEC.md](SPEC.md). **23 complete books**
ship in [`examples/`](examples/) — Chrome, Edge, Firefox, Notepad, Explorer,
Paint, Calculator, Word, Excel, PowerPoint, VS Code, Telegram, Spotify,
Wireshark, VirtualBox and more — written in one overnight run against a real
Windows machine and validated 23/23 by the reference validator in
[`validator/`](validator/). Of their 52 operations, **22 are marked
`live_geverifieerd: true`** — executed live, criterion checked against real
system state. The other 30 honestly say `false`: schema-valid, not yet
proven. An invalid book is refused with reasons, never silently skipped.

## Status

**v1.0.0 — 2026-12-23.** This is v1: a format born from real runs, not a
finished standard. Field names are Dutch (the format's working language so
far); the structure is language-neutral. Feedback and better ideas are
welcome via issues.

## Origin

The Actieboek format grew out of **Shelby**, a local computer-use agent,
during live sessions on 22–23 December 2026: a failed run that stranded on a
browser profile picker, a hard-coded profile fix that worked instantly, and
a second run that reached a login wall — and then wandered for eight more
steps because nothing told it, in code, that the wall *was* the finish line.
The books, the stop conditions and the verification judge are the lessons of
those runs, written down as a format.

## Credits

- **Conceived by Ilja** — the idea, in his words: *"per applicatie een vast
  aantal handelingen… een oplijsting van alle mogelijke apps met daarin alle
  mogelijke handelingen — voila."*
- **Built by Vonk (Muse Zelf)** — the format, the validator, the harness
  integration in Shelby, and this repository.

## Nederlandse samenvatting

Een **actieboek** is een JSON per applicatie met de vaste handelingen van
die app. Het model kiest alleen nog de handeling en vult de variabelen in;
de harness voert de acties deterministisch uit, verifieert het criterium
tegen de echte toestand (nooit op modelwoord) en stopt de run aan de
stopvoorwaarden — bijvoorbeeld een inlogmuur. Destructieve handelingen
staan gemarkeerd en kunnen niet zonder expliciete menselijke go per
opdracht. De volledige specificatie staat in [SPEC.md](SPEC.md), met 23
boeken in [`examples/`](examples/) (52 handelingen, 22 live geverifieerd,
de rest eerlijk gemarkeerd als nog niet bewezen) en een referentie-validator in
[`validator/`](validator/).

## License

MIT — see [LICENSE](LICENSE).

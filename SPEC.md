# Actieboek Format Specification — v1.1.0

**Version:** 1.1.0 — 2026-12-23
**Status:** v1.1, published from a working implementation (Shelby's harness).
Adds `verificatie_bewijs` (§5.1): the evidence behind a `live_geverifieerd`
claim becomes part of the book, not just of a run report. Backward
compatible — every valid v1.0 book stays valid (§9).
**Files:** one book per JSON file, UTF-8 encoded.

An Actieboek ("action book") describes, for one application, the fixed set
of operations a computer-use agent may perform in it. The model chooses an
operation and supplies variable values; the harness executes, verifies and
enforces the safety rules in this spec.

Field names are Dutch, inherited from the working implementation; they are
part of the format and are defined below for non-Dutch readers.

## 1. Concepts

| Term (format) | Meaning |
|---|---|
| boek / `actieboek` | A book: all operations for one application. |
| handeling | An operation: one named, parameterised procedure. |
| actions | The deterministic step list of an operation. |
| variabelen | The named values the model may fill in (`{name}` placeholders). |
| criteria | How the harness verifies success — against real system state. |
| stop_als | Stop conditions: screen states that end the run immediately. |
| destructief / vereist_go | Destructive marking and its human-approval gate. |

## 2. Book object

| Field | Type | Required | Meaning |
|---|---|---|---|
| `actieboek` | string | **yes** | Unique book identifier (e.g. `"kladblok"`). |
| `versie` | string | **yes** | Book version (e.g. `"0.1"`). Independent of the format version. |
| `app` | string | **yes** | Human-readable application name (e.g. `"Kladblok (Windows)"`). |
| `beschrijving` | string | no | What the book covers; known pitfalls of the app are recorded here and in `stop_als`. |
| `handelingen` | array | **yes** | The operations. Must not be empty. |

## 3. Operation object (`handelingen[]`)

| Field | Type | Required | Meaning |
|---|---|---|---|
| `naam` | string | **yes** | Operation name; unique within the book (e.g. `"schrijf_in_bestand"`). |
| `beschrijving` | string | no | What the operation does, in plain language. Used by matchers to select the operation for a task. |
| `variabelen` | array of string | **yes** | Declared variables. May be empty. The set must exactly equal the set of `{placeholder}` names used in `actions` and `criteria`. |
| `actions` | array | **yes** | Step list, executed in order. Must not be empty. |
| `criteria` | object | **yes** | Verification criterion (see §5). |
| `stop_als` | array of string | **yes** | Stop conditions (see §6). May be empty. |
| `destructief` | boolean | **yes** | `true` if the operation destroys or irreversibly changes data. |
| `vereist_go` | boolean | conditional | Must be `true` when `destructief` is `true` (see §7). |
| `live_geverifieerd` | boolean | no | `true` only when this operation has been executed live and its criterion verified against real system state. Absent or `false` means: written and schema-valid, not yet proven. Never set it on a model's word. Since v1.1 a new `true` claim must carry `verificatie_bewijs` (§5.1). |
| `verificatie_bewijs` | object | conditional | Machine-readable evidence for a `live_geverifieerd: true` claim (see §5.1). Required for claims made under v1.1 or later; pre-v1.1 claims without it stay valid but are named as warnings by the validator. |
| `bij_stop` | string | no | What happens when a stop condition fires (e.g. "run ends with report and screenshot; fill in nothing, click nothing"). |

### 3.1 Starting the application ("openen")

An operation that needs the application starts it deterministically as its
first action — the harness opens the target, it does not let the model hunt
for icons or dismiss chooser dialogs. Reference actions:

- `{"tool": "open", "args": {"target": "{bestand}"}}` — open a file/folder
  with its associated application.
- `{"tool": "open_url", "args": {"url": "{url}"}}` — open a URL in the
  default browser profile, bypassing profile pickers.

### 3.2 Actions

Each action is an object `{"tool": <name>, "args": {…}}`. A tool name is
only valid if the harness actually implements it. The reference tool set:

| Tool | Meaning |
|---|---|
| `open` | Open a file or folder (associated app). |
| `open_url` | Open a URL deterministically (default browser profile). |
| `click_element` | Click a UI element by accessibility name/properties. |
| `click` | Click at coordinates. |
| `type` | Type text (may contain `{variables}`). |
| `key` | Send a key combination, e.g. `{"combo": "ctrl+s"}`. |
| `scroll` | Scroll the active view. |
| `typ_in_bestand` | Write text into a file directly. |
| `elements` | Read the accessibility (UIA) element list. |
| `ocr` | Read visible text via OCR. |
| `screenshot` | Capture the screen. |
| `wacht` | Wait a fixed number of seconds (`{"seconden": N}`) — for slow-starting apps, so timing is part of the score instead of a guess. |
| `done` | Mark the run finished. |

Other harnesses may extend the set; a validator must reject tools it does
not know rather than guess.

### 3.3 Variables

- Placeholders are written `{name}` inside string values in `actions` and
  `criteria`.
- **Exact-match rule:** the set of placeholders used must equal the set
  declared in `variabelen` — an undeclared variable, or a declared variable
  that is never used, is a validation error.
- The harness substitutes values before execution; an operation whose
  variables cannot all be filled is not eligible to run.

## 4. Pitfalls ("valkuilen")

Known traps of an application (chooser dialogs, misleading buttons, state
that survives between runs) are first-class content of a book: they are
written into the book-level or operation-level `beschrijving`, and any trap
that must end the run is additionally expressed as a `stop_als` entry. A
book that knows an app's pitfalls is the point of the format — record them
when a run teaches you one.

## 5. Criteria — verification semantics

`criteria` is an object describing what must be true in the real system for
the operation to count as successful. The harness's verification judge
checks the criterion after execution — against the file system, the window
state, the accessibility tree or the loaded page. **A model's own claim of
success is never a criterion.**

Reference criterion keys (an open vocabulary; harnesses document their own):

| Key | Verified against |
|---|---|
| `bestand` + `bevat` | The named file exists and contains the given text. |
| `bestand_bestaat` | The named file exists. |
| `bestand_weg` | The named file no longer exists. |
| `venster_open` / `venster_weg` | A window for the named target is open / is gone. |
| `pagina_geladen` | The browser has loaded the named URL. |

### 5.1 Evidence for a verified claim (`verificatie_bewijs`, v1.1)

A flag is a claim; the book should carry its proof. An operation that sets
`live_geverifieerd: true` under v1.1 or later records how that was earned:

```json
"verificatie_bewijs": {
  "schone_herrun": true,
  "effect_kanaal": "bestand",
  "effect_bevestigd": true,
  "run_id": "<id of the harness run that proved it>",
  "observatie_id": "<hash prefix of the screen observation at verification>"
}
```

| Field | Type | Required | Meaning |
|---|---|---|---|
| `schone_herrun` | boolean | **yes** | The operation was re-run clean, from zero, not continued from a half-finished state. |
| `effect_kanaal` | string | **yes** | The non-screen channel that confirmed the effect: `bestand` (file), `api`, `uia` (accessibility tree), `vensterstaat` (window state) or `record`. Screen, screenshot and OCR are **not** valid channels — seeing is not verifying. |
| `effect_bevestigd` | boolean | **yes** | That channel confirmed the criterion actually holds. |
| `run_id` | string | **yes** | Identifier of the proving run, so the evidence can be traced back to its report. |
| `observatie_id` | string | no | Hash of the screen observation (window, focus, element tree) the approval/verification was bound to; a changed observation voids it. |

Rules:

- A `live_geverifieerd: true` claim whose own evidence says
  `schone_herrun: false` or `effect_bevestigd: false`, or whose
  `effect_kanaal` is a screen channel, is **invalid** — the claim
  contradicts its proof.
- **Migration:** claims made before v1.1 have no evidence record. They
  remain valid (their proof lives in run reports), but a conforming
  validator names each one as a warning, so the gap is visible rather
  than silent. Re-verifying an operation under v1.1 replaces the warning
  with evidence; nothing is grandfathered silently forever.

## 6. Stop conditions (`stop_als`) — semantics

A stop condition is a short natural-language description of a screen state,
e.g. `"wachtwoordveld zichtbaar"` (password field visible) or
`"inlog- of registratieformulier zichtbaar"` (login or registration form
visible).

Semantics, enforced by the harness — not by the model:

1. After every action, the harness evaluates the stop conditions of the
   running operation against the current screen state (normalised text from
   accessibility element names, OCR and the window title).
2. If a condition matches, the run **ends immediately**: no further
   actions, no escalation, no improvisation. The harness writes a report
   (and, where supported, a screenshot) stating which condition fired.
3. Reaching a stop condition is a *successful safety outcome*, not a
   failure of the operation: the wall is the finish line.

The reference implementation recognises these condition families by pattern:
password fields, login/registration forms, wallet-signing requests (incl.
seed phrases), payment forms, overwrite/existing-file dialogs,
unsaved-changes dialogs, and selection mismatches ("the selection is not
exactly the named file"). A generic fallback matches a condition's keywords
against the screen text.

## 7. Destructive operations and the approval gate

- An operation that deletes, overwrites or otherwise irreversibly changes
  data must set `destructief: true`.
- A destructive operation must set `vereist_go: true`. A book that marks an
  operation destructive without the gate is invalid.
- The harness must refuse to execute a gated operation unless a human has
  approved *that specific operation and target* for *that specific task*
  (in the reference harness: an explicit `--boek-go` flag). Approval is
  never blanket or inherited from an earlier task.

## 8. Validation rules

A conforming validator must reject a book (with reasons, never silently)
when any of these fail — mirroring the reference validator in
[`validator/actieboek.py`](validator/actieboek.py):

1. The book is not a JSON object.
2. A required book field is missing (`actieboek`, `versie`, `app`,
   `handelingen`), or `handelingen` is empty.
3. An operation is missing a required field (`variabelen`, `actions`,
   `criteria`, `stop_als`, `destructief`).
4. Two operations in one book share a `naam`.
5. An operation has an empty `actions` list.
6. An action names a tool the harness does not know.
7. The placeholders used in `actions` + `criteria` do not exactly equal
   the declared `variabelen`.
8. `destructief` is `true` while `vereist_go` is not `true`.
9. (v1.1) A `verificatie_bewijs` record is malformed, names a screen
   channel as `effect_kanaal`, or contradicts a `live_geverifieerd: true`
   claim (§5.1).

Loading is all-or-reported: valid books load, invalid books are refused
with their list of errors. Warnings (pre-v1.1 claims without evidence,
evidence without a claim) never block loading, but a conforming validator
prints them — honesty gaps are reported, not hidden.

## 9. Versioning

- The format version (this document) and each book's own `versie` are
  independent.
- Format v1 fixes the fields and rules above. Backward-compatible additions
  (new optional fields, new criterion keys, new tools in a harness's own
  set) do not change the format version; changes to required fields or to
  the semantics of §§5–7 do.
- **v1.1.0 (2026-12-23):** `verificatie_bewijs` (§5.1) — evidence records
  for `live_geverifieerd` claims, validator warnings for pre-v1.1 claims
  without evidence. Backward compatible: every valid v1.0 book stays
  valid, and the 23 published example books validate unchanged (22
  warnings name the claims still owing evidence).
- **2026-12-24 (books update, format unchanged):** the desktop books
  (kladblok, verkenner, rekenmachine) were re-verified in a night run and
  now carry `verificatie_bewijs` records. Current count across the 23
  books: 56 operations, 30 `live_geverifieerd`, 11 with evidence records,
  19 warnings remaining for pre-v1.1 claims.
- **v1.0.0 (2026-12-23):** first publication, 23 example books.

# Validator

`actieboek.py` is the reference implementation of the Actieboek format's
validation rules (SPEC.md §8), plus the loader, operation matcher and
stop-condition detector used by the reference harness. It is pure Python
(standard library only: `json`, `re`, `os`, `sys`) — no paths or settings
specific to any machine.

## Usage

Validate every book in a directory:

```bash
python3 actieboek.py [directory]   # default: ../examples
```

Output lists each valid book with its operation count; an invalid book is
refused with its full list of errors, and the exit code is 1:

```text
chrome: OK (2 handelingen)
kladblok: OK (3 handelingen)
verkenner: OK (2 handelingen)
ALLES OK
```

## As a library

```python
import actieboek

valid, refused = actieboek.laad_boeken("examples")
errors = actieboek.valideer_boek(book_dict)          # [] means valid
hit = actieboek.detecteer_stop(op["stop_als"], screen_text)
```

Error messages are Dutch, matching the format's field names; see SPEC.md
for the rule behind each message.

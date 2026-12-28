#!/usr/bin/env python3
"""Synchronizuj wykaz MZ, zachowując historię HospitalAPP. Python 3.12 i curl."""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from zoneinfo import ZoneInfo

URL = "https://www.gov.pl/web/zdrowie/wykaz-prac-legislacyjnych"
LABEL = "Wykaz prac legislacyjnych Ministra Zdrowia"
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "mz-legislation.json"
LIMIT = 80
MAX_BYTES = 10 * 1024 * 1024
MAX_TIME = 90
DELAYS = (0, 5, 20)
TRANSIENT_CURL = {5, 6, 7, 16, 18, 28, 52, 55, 56, 92}
TRANSIENT_HTTP = {408, 425, 429, 500, 502, 503, 504}
METRICS = (
    "%{stderr}http=%{http_code} dns=%{time_namelookup} tcp=%{time_connect} "
    "tls=%{time_appconnect} first=%{time_starttransfer} total=%{time_total} "
    "bytes=%{size_download}\\n"
)

LP = "Lp."
NUMBER = "Nr w Wykazie"
TITLE = "Tytuł rozporządzenia"
SUMMARY = "Istota rozwiązań, które planuje się zawrzeć w projekcie:"
PERIOD = "Planowany termin wydania / Publikacja w Dz. U"
WITHDRAWN = "Przyczyny rezygnacji z prac nad projektem"
REQUIRED = {LP, NUMBER, TITLE, SUMMARY, PERIOD, WITHDRAWN}


def fetch():
    """Oddzielne procesy curl zapobiegają łączeniu niepełnych odpowiedzi."""
    for attempt, delay in enumerate(DELAYS, 1):
        if delay:
            time.sleep(delay)
        ipv4 = attempt == 2
        cmd = [
            "curl", "-q", "--location", "--max-redirs", "5", "--proto", "=https",
            "--compressed", "--fail", "--silent", "--show-error",
            "--connect-timeout", "15", "--max-time", str(MAX_TIME),
            "--max-filesize", str(MAX_BYTES), "--write-out", METRICS,
        ]
        if ipv4:
            cmd.append("--ipv4")
        prefix = f"MZ {attempt}/{len(DELAYS)} ({'IPv4' if ipv4 else 'auto'})"
        try:
            result = subprocess.run(cmd + [URL], capture_output=True, timeout=MAX_TIME + 5)
        except subprocess.TimeoutExpired:
            print(f"{prefix}: przekroczono limit procesu curl", file=sys.stderr)
            continue
        detail = " ".join(result.stderr.decode("utf-8", "replace").split())[-500:]
        code = result.returncode
        print(f"{prefix}: curl={code} {detail}", file=sys.stderr)
        match = re.search(r"\bhttp=(\d{3})\b", detail)
        status = int(match[1]) if match else None
        if code == 0 and status == 200 and result.stdout:
            if len(result.stdout) > MAX_BYTES:
                raise ValueError("Odpowiedź MZ przekracza limit rozmiaru")
            return result.stdout.decode("utf-8-sig")
        if (code in TRANSIENT_CURL or (code in {0, 22} and status in TRANSIENT_HTTP)
                or (code == 0 and status == 200 and not result.stdout)):
            continue
        raise RuntimeError(f"Błąd pobierania MZ (curl={code}, HTTP={status})")
    raise RuntimeError(f"Wyczerpano próby pobrania MZ ({len(DELAYS)})")


def clean(value):
    return " ".join(value.split())


def project_id(number):
    slug = re.sub(r"[^a-z0-9]+", "-", number.lower()).strip("-")
    if not slug:
        raise ValueError("Nieprawidłowy numer projektu MZ")
    return "mz-register-" + slug


def parse_register(page):
    blocks = re.findall(
        r"""<pre\b[^>]*?\sid\s*=\s*["']registerData["'][^>]*>(.*?)</pre\s*>""",
        page, re.I | re.S,
    )
    if len(blocks) != 1:
        raise ValueError("Oczekiwano jednego bloku registerData")
    payload = json.loads(unescape(blocks[0]))
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), str):
        raise ValueError("Brak tekstu CSV w registerData.data")
    date = re.search(r"stan na\s+(\d{1,2}\.\d{1,2}\.\d{4})", str(payload.get("description")), re.I)
    as_of = datetime.strptime(date[1], "%d.%m.%Y").date().isoformat() if date else None
    reader = csv.DictReader(io.StringIO(payload["data"].lstrip("\ufeff"), newline=""),
                            delimiter=";", strict=True)
    fields = [name.strip() for name in reader.fieldnames or []]
    if not REQUIRED.issubset(fields) or len(fields) != len(set(fields)):
        raise ValueError("Brak wymaganych kolumn MZ lub powtórzony nagłówek")
    reader.fieldnames = fields
    active, ids, positions = [], set(), set()
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"Niezgodna liczba kolumn CSV, linia {reader.line_num}")
        lp = row[LP].strip()
        if not lp.isdecimal() or int(lp) <= 0 or int(lp) in positions:
            raise ValueError(f"Błędna lub powtórzona Lp. w linii {reader.line_num}")
        positions.add(int(lp))
        key = project_id(row[NUMBER].strip())
        if key in ids:
            raise ValueError(f"Powtórzony identyfikator {key}")
        ids.add(key)
        # Rzeczywisty wykaz zawiera także starsze wiersze bez tytułu.
        if row[TITLE].strip() and not row[WITHDRAWN].strip():
            active.append((int(lp), key, row))
    if not active:
        raise ValueError("Brak aktywnych projektów w wykazie")
    active.sort(reverse=True, key=lambda x: x[0])
    return active, ids, as_of


def validate_history(data):
    if (not isinstance(data, dict) or not isinstance(data.get("meta"), dict)
            or not isinstance(data.get("items"), list)):
        raise ValueError("Nieprawidłowa struktura dotychczasowego rejestru")
    old = {}
    for item in data["items"]:
        key = item.get("id") if isinstance(item, dict) else None
        if not isinstance(key, str) or not key.strip() or key in old:
            raise ValueError("Brak lub duplikat id w historii")
        old[key] = item
    if not old or data["meta"].get("projectCount", len(old)) != len(old):
        raise ValueError("Liczba pozycji nie zgadza się z meta.projectCount")
    return old


def make_item(key, row, previous, now):
    previous = previous.copy()
    previous.pop("archived", None)
    number = row[NUMBER].strip()
    title, summary, period = (clean(row[field]) for field in (TITLE, SUMMARY, PERIOD))
    # Zachowaj algorytm i identyfikatory wersji 2.0.
    fingerprint = hashlib.sha256((number + title + summary + period).encode()).hexdigest()
    fresh = not previous
    changed = not fresh and previous.get("sourceFingerprint") != fingerprint
    status = "Nowy w wykazie" if fresh else "Zaktualizowany" if changed else "W wykazie MZ"
    return {
        **previous,
        "id": key, "type": "Projekt rozporządzenia Ministra Zdrowia",
        "title": f"{number} · {title}", "publicationDate": previous.get("publicationDate"),
        "updatedAt": now if fresh or changed else previous.get("updatedAt") or now,
        "date": now[:10], "dateLabel": "Stan wykazu MZ", "shortStatus": status,
        "summary": summary or None, "summaryStatus": "ready" if summary else "pending",
        "summaryProvider": "Ministerstwo Zdrowia" if summary else None,
        "firstSeenAt": previous.get("firstSeenAt") or now, "lastSeenAt": now,
        "isNew": fresh, "sourceFingerprint": fingerprint, "url": URL,
        "source": LABEL, "plannedPeriod": period or None,
    }


def merge(existing, page, now):
    old = validate_history(existing)
    meta = existing["meta"]
    active, ids, as_of = parse_register(page)
    checked = datetime.fromisoformat(now)
    if checked.tzinfo is None:
        raise ValueError("Brak strefy czasowej odczytu")
    if meta.get("checkedAt") and checked < datetime.fromisoformat(meta["checkedAt"]):
        raise ValueError("Data odczytu poprzedza dotychczasowe sprawdzenie")
    if as_of and as_of > checked.astimezone(ZoneInfo("Europe/Warsaw")).date().isoformat():
        raise ValueError("Data wykazu MZ jest w przyszłości")
    prior_date = meta.get("sourceAsOf")
    if prior_date and (not as_of or as_of < prior_date):
        raise ValueError("Brakuje daty wykazu lub otrzymano starszą wersję")
    previous_ids = {key for key in old if key.startswith("mz-register-")}
    expected = min(LIMIT, len(previous_ids))
    if len(active) < expected or len(previous_ids.intersection(ids)) * 2 < expected:
        raise ValueError("Podejrzanie niepełny lub obcy wykaz MZ")
    # Również ucięty CSV może zawierać ponad 80 poprawnych wierszy.
    previous_size = meta.get("sourceRowCount")
    if previous_size and len(ids) < previous_size and (not as_of or as_of == prior_date):
        raise ValueError("Liczba wierszy spadła bez nowszej daty wykazu")

    current = [make_item(key, row, old.get(key, {}), now) for _, key, row in active[:LIMIT]]
    seen = {item["id"] for item in current}
    items = list(current)
    for key, item in old.items():
        if key in seen:
            continue
        if key.startswith("mz-register-"):
            item = {**item, "isNew": False, "archived": True, "shortStatus": "Zapisany w historii"}
        items.append(item)
    return {
        **existing,
        "meta": {
            **meta,
            "title": "Legislacja Ministerstwa Zdrowia", "checkedAt": now,
            "sourceStatus": "official-mz-register", "sourceUrl": URL, "sourceLabel": LABEL,
            "sourceAsOf": as_of, "sourceRowCount": len(ids),
            "projectCount": len(items), "visibleAtSourceCount": len(current),
            "newSincePreviousCheck": sum(x["isNew"] for x in current),
            "updatedSincePreviousCheck": sum(x["shortStatus"] == "Zaktualizowany" for x in current),
            "failedProjectCount": 0, "summaryMode": "official-register",
            "note": "Do 80 najnowszych aktywnych projektów MZ oraz zachowana historia MZ i RCL.",
        },
        "items": items,
    }


def atomic_save(path, document, original):
    content = json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    mode = stat.S_IMODE(path.stat().st_mode)
    stream = tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write(content.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        temp.chmod(mode)
        if path.read_bytes() != original:
            raise RuntimeError("Rejestr zmienił się podczas importu. Ponów synchronizację")
        os.replace(temp, path)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Pobierz i sprawdź bez zapisu")
    args = parser.parse_args(argv)
    try:
        # Rejestr jest śledzony w Git. Jego utrata nie może inicjować pustej historii.
        original = OUTPUT.read_bytes()
        existing = json.loads(original.decode("utf-8"))
        validate_history(existing)
        page = fetch()
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        document = merge(existing, page, now)
        if not args.dry_run:
            atomic_save(OUTPUT, document, original)
    except (OSError, ValueError, RuntimeError, csv.Error, TypeError) as exc:
        print(f"MZ: {exc}. Nie zapisano aktualizacji.", file=sys.stderr)
        return 1
    meta = document["meta"]
    print(f"{'Podgląd bez zapisu' if args.dry_run else 'Zapisano'}: {meta['projectCount']} "
          f"pozycji, w oknie MZ {meta['visibleAtSourceCount']}, "
          f"nowe {meta['newSincePreviousCheck']}, zmienione {meta['updatedSincePreviousCheck']}, "
          f"wiersze CSV {meta['sourceRowCount']}, stan źródła {meta['sourceAsOf'] or 'nieznany'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

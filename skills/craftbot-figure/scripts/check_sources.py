#!/usr/bin/env python3
"""Compare figure citations and verbatim spans with local Europe PMC core records."""
import argparse
from html import unescape
import json
from pathlib import Path
import re
import sys
import unicodedata


def clean(value):
    if not isinstance(value, (str, int)) or isinstance(value, bool):
        raise ValueError("expected a string or integer")
    return " ".join(unicodedata.normalize("NFC", str(value)).split())


def required(entry, key):
    if key not in entry or not clean(entry[key]):
        raise ValueError(f"missing or empty {key}")
    return clean(entry[key])


def local(base, path):
    target = (base / path).resolve()
    if not target.is_relative_to(base):
        raise ValueError("source outside manifest directory")
    return target.read_text(encoding="utf-8-sig")


def plain(value):
    # Remove common inline markup in the source only. Keep Greek symbols and signs.
    value = re.sub(r"</?(?:i|b|em|strong|sup|sub)\s*>", "", value, flags=re.I)
    value = re.sub(r"</?(?:p|br)\s*/?>", " ", value, flags=re.I)
    return clean(unescape(value))


def metadata(record):
    if not isinstance(record, dict):
        raise ValueError("expected a Europe PMC core record")
    if "resultList" in record:
        records = record["resultList"]["result"]
        if len(records) != 1 or int(record.get("hitCount", 1)) != 1:
            raise ValueError("save one Europe PMC core record per source")
        record = records[0]
    journal = record["journalInfo"]
    authors = record["authorList"]["author"]
    return {
        "pmid": clean(record.get("pmid", "")),
        "doi": clean(record.get("doi", "")),
        "title": plain(record["title"]),
        "journal": plain(journal["journal"]["title"]),
        "year": clean(record["pubYear"]),
        "first_author": clean(authors[0]["lastName"]),
        "volume": clean(journal.get("volume", "")),
    }, record.get("abstractText", "")


def compare(base, entry):
    allowed = {"label", "record", "pmid", "doi", "title", "journal", "year",
               "first_author", "volume", "quotes", "text", "locator"}
    if set(entry) - allowed:
        raise ValueError("unknown field(s) " + ", ".join(sorted(set(entry) - allowed)))
    ids = [key for key in ("pmid", "doi") if key in entry]
    if not ids:
        raise ValueError("supply pmid or doi")
    data = json.loads(local(base, required(entry, "record")))
    actual, abstract = metadata(data)
    fields = ids + ["title", "journal", "year", "first_author"]
    if "volume" in entry:
        fields.append("volume")
    issues = []
    for key in fields:
        wanted, found = required(entry, key), actual[key]
        if key in ("journal", "doi"):
            wanted, found = wanted.casefold(), found.casefold()
        if key == "title":
            wanted, found = wanted.removesuffix("."), found.removesuffix(".")
        if wanted != found:
            issues.append(key + " mismatch")

    quotes = entry.get("quotes", [])
    if not isinstance(quotes, list) or any(not isinstance(q, str) or not clean(q) for q in quotes):
        raise ValueError("quotes must be a list of non-empty strings")
    if "text" in entry or "locator" in entry:
        if not quotes:
            raise ValueError("supply quotes for a full-text check")
        where = required(entry, "locator")
        # The first line binds this manually checked excerpt to its article.
        header, _, excerpt = local(base, required(entry, "text")).partition("\n")
        if clean(header).casefold() not in {f"{k} {actual[k]}".casefold() for k in ids}:
            issues.append("excerpt article ID mismatch")
        source = clean(excerpt)
    else:
        where = "abstract"
        source = plain(abstract or "")
    notes = []
    for index, quote in enumerate(quotes, 1):
        span = clean(quote)
        start = source.find(span)
        if start < 0:
            issues.append(f"quote {index} absent from {where} (check original or obtain PDF)")
        else:
            note = f"{where} {start + 1}-{start + len(span)}"
            if source.find(span, start + 1) >= 0:
                note += " (multiple matches, check context)"
            notes.append(note)
    return issues, notes


def check(manifest):
    spec = json.loads(manifest.read_text(encoding="utf-8-sig"))
    entries = spec["sources"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("sources must be a non-empty list")
    failed = 0
    for i, entry in enumerate(entries, 1):
        label = required(entry, "label")
        try:
            issues, notes = compare(manifest.resolve().parent, entry)
        except FileNotFoundError:
            issues, notes = ["missing record or excerpt (obtain original)"], []
        if issues:
            failed += 1
            print(f"{i}. {label} — REVIEW — " + ", ".join(issues))
        else:
            detail = ", ".join(notes) if notes else "metadata only"
            print(f"{i}. {label} — MATCH — " + detail)
    print(f"{len(entries)} local comparisons. {failed} need review. Check context and rights manually.")
    return int(bool(failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        return check(args.manifest)
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())

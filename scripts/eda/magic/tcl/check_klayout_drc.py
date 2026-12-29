#!/usr/bin/env python3
"""Fail if a KLayout DRC report (.lyrdb) has violations of non-allowed rules.

Usage: check_lyrdb.py report.lyrdb [more.lyrdb ...]
Exit:  0 = pass, 1 = violations, 2 = usage error or unreadable report

The ALLOWED_RULES environment variable (space-separated, exact rule names)
lists rules to ignore. By default, none are.
"""
import collections
import os
import sys
import xml.etree.ElementTree as ET

def violations(path):
    """Return {rule name: count} for one report."""
    root = ET.parse(path).getroot()
    items = root.find("items")
    if root.tag != "report-database" or items is None:
        raise ValueError("not a KLayout report database")
    return collections.Counter(
        item.findtext("category", "<no category>").strip().strip("'")
        for item in items.findall("item")
    )


def main(paths):
    if not paths:
        print(__doc__, file=sys.stderr)
        return 2

    allowed = set(os.environ.get("ALLOWED_RULES", "").split())
    status = 0
    for path in paths:
        try:
            counts = violations(path)
        except (OSError, ET.ParseError, ValueError) as err:
            print(f"ERROR {path}: {err}", file=sys.stderr)
            return 2

        for rule, n in sorted(counts.items()):
            label = "ignored" if rule in allowed else "FAIL   "
            print(f"  {label} {rule}: {n}")
        failed = bool(set(counts) - allowed)
        print(f"{path}: {'FAIL' if failed else 'PASS'}")
        if failed:
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
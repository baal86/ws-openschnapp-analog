"""Combine saved Averif scorecards and their individual measurements offline."""
import argparse
from html import escape
from itertools import product
from pathlib import Path
import shlex
import subprocess

import pandas as pd
import yaml


def points(data):
    for check, group in data.groupby("check", sort=True):
        keys = [k for k in group if k.startswith("cond.") and group[k].notna().any()]
        yield (f"<details><summary>{escape(check)} <small>({len(group)})</small></summary>"
               '<div class="scroll"><table><thead><tr><th>Conditions</th><th>Value</th>'
               '<th>Unit</th><th>Status</th><th>Reason</th></tr></thead><tbody>')
        for row in group.sort_values(keys).to_dict("records"):
            conditions = " · ".join(f"{k[5:]}={row[k]}" for k in keys if pd.notna(row[k]))
            cells = [conditions, row["value"], row["unit"], row["status"], row["reason"]]
            yield '<tr class="point">' + "".join(
                f"<td>{escape(str(v)) if pd.notna(v) else ''}</td>" for v in cells
            ) + "</tr>"
        yield "</tbody></table></div></details>"


def scorecard(args, dut, view, prefix):
    project = args.sim / dut
    path = subprocess.check_output(
        [*shlex.split(args.averif), "show", view, "--path"], cwd=project, text=True
    ).strip()
    md = project / path
    meta = yaml.safe_load(md.with_suffix(".yaml").read_text(encoding="utf-8"))
    data = pd.read_parquet(md.parent / "results.parquet")
    invocation = meta["invocation"]
    expected = {check["id"]: check["n_points"] for check in meta["checks"]}
    if (not invocation or invocation not in md.read_text(encoding="utf-8")
            or meta["design"]["name"] != view or data.empty
            or set(data["invocation"]) != {invocation} or set(data["design"]) != {view}
            or data["check"].value_counts(dropna=False).to_dict() != expected):
        raise ValueError(f"inconsistent scorecard or result rows in {md.parent}")

    # Pandoc prefixes both heading IDs and local references in each HTML fragment.
    body = subprocess.check_output([
        *shlex.split(args.pandoc), "--from=gfm-raw_html", "--to=html5",
        "--embed-resources", "--fail-if-warnings", f"--id-prefix={prefix}-", md.name
    ], cwd=md.parent, text=True)
    plots = body.count("<img ")
    links = [f'<a href="#{prefix}-data">All {len(data)} rows</a>']
    if f'id="{prefix}-overview"' in body:
        links.insert(0, f'<a href="#{prefix}-overview">Overview</a>')
    if f'id="{prefix}-figures"' in body:
        links.append(f'<a href="#{prefix}-figures">{plots} plots</a>')
    nav = " · ".join(links)
    label = escape(f"{dut} / {view}")
    counts = meta["counts"]
    index = f"""<tr><td><a href="#{prefix}">{label}</a></td>
      <td>{escape(meta['verdict'])}</td><td>{int(counts['passed'])}</td>
      <td>{int(counts['info'])}</td><td>{nav}</td></tr>"""
    card = f"""<section id="{prefix}">
      <nav><a href="#index">↑ Index</a> &nbsp; {label} &nbsp; {nav}</nav>
      <p>{escape(meta['project'])} · {escape(str(meta['created']))}</p>
      {body}
      <h2 id="{prefix}-data">All results · {label}</h2>
      <p>Expand a check for individual values. Conditions override the simulation
      parameters above. mc identifies a Monte Carlo draw. Status describes
      evaluation. The scorecard above reports limits and verdicts.</p>
      {''.join(points(data))}</section>"""
    return index, card, len(data), plots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sim", type=Path)
    parser.add_argument("--averif", required=True)
    parser.add_argument("--pandoc", required=True)
    parser.add_argument("--dut", nargs="+", required=True)
    parser.add_argument("--view", nargs="+", required=True)
    args = parser.parse_args()
    index, cards = [], []
    rows = plots = 0
    for n, (dut, view) in enumerate(product(args.dut, args.view)):
        try:
            entry, card, size, images = scorecard(args, dut, view, f"card{n}")
        except (OSError, ValueError, TypeError, KeyError, yaml.YAMLError,
                subprocess.CalledProcessError) as exc:
            raise SystemExit(f"Cannot render saved {dut} / {view} results: {exc}") from exc
        index.append(entry)
        cards.append(card)
        rows += size
        plots += images

    css = Path(__file__).with_suffix(".css").read_text(encoding="utf-8")
    report = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Analog verification results</title><style>{css}</style></head>
<body><header id="index"><strong>AVERIF / {escape(args.sim.resolve().parent.name)}</strong>
<h1>Analog verification results</h1>
<p>{len(cards)} scorecards · {rows:,} result rows · {plots} plots</p>
<p>PASS counts checks with limits. INFO counts measurements without limits.</p></header>
<div class="scroll"><table><thead><tr><th>Device / view</th><th>Verdict</th>
<th>PASS</th><th>INFO</th><th>Jump to</th></tr></thead><tbody>{''.join(index)}</tbody>
</table></div>{''.join(cards)}<p><a href="#index">Back to index</a></p></body></html>"""
    output = args.sim / "verification.html"
    output.write_text(report, encoding="utf-8")
    print(output.resolve())


if __name__ == "__main__":
    main()

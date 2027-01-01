"""Sukuria site/index.html su naujausiomis kainomis. Naudoja degalu_kainos.py."""
import html
import io
import pathlib
import sys

import pandas as pd

from degalu_kainos import atsisiusti, nuskaityti, rasti_excel

saltinis = sys.argv[1] if len(sys.argv) > 1 else io.BytesIO(atsisiusti(rasti_excel()))
t = nuskaityti(saltinis)

data = ""
datos_st = next((s for s in t.columns if "data" in s.lower()), None)
if datos_st:
    datos = pd.to_datetime(t[datos_st], errors="coerce")
    t = t[datos == datos.max()].drop(columns=[datos_st])
    data = f"{datos.max():%Y-%m-%d}"

tekstas = t.fillna("").astype(str).agg(" | ".join, axis=1).str.lower()
dyz = next((s for s in t.columns if s.lower() == "d" or "dyzel" in s.lower()), None)

if not dyz:
    sys.exit("Nerastas dyzelino stulpelis.")
kiti = [s for s in t.columns if s != dyz and any(x in s.lower() for x in ("95", "benzin", "snd", "lpg"))]
t = t[pd.to_numeric(t[dyz].astype(str).str.replace(",", "."), errors="coerce") > 0].drop(columns=kiti)
tekstas = tekstas.loc[t.index]

dalys, viso = [], 0
for pavadinimas, sablonas in [
    ("Kužiai", r"kužių k|kužių mstl|kužiai|kužiuose"),
    ("Šiaulių miestas", r"šiaulių m\. sav|šiaulių miesto"),
]:
    r = t[tekstas.str.contains(sablonas)]
    kaina = pd.to_numeric(r[dyz].astype(str).str.replace(",", "."), errors="coerce")
    r = r.loc[kaina.sort_values().index]
    viso += len(r)
    lentele = r.fillna("–").to_html(index=False, border=0) if len(r) else "<p>Nerasta.</p>"
    dalys.append(f"<h2>{pavadinimas}</h2><div>{lentele}</div>")

if not viso:
    sys.exit("Nerasta nė vienos degalinės, puslapis neatnaujinamas.")

puslapis = f"""<!doctype html><html lang="lt"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dyzelino kainos</title>
<style>:root{{color-scheme:light dark}}body{{font:15px system-ui;margin:1rem}}
div{{overflow-x:auto}}td,th{{padding:.5rem;border-bottom:1px solid #8886;text-align:left}}
table{{border-collapse:collapse}}</style>
<h1>Dyzelino kainos</h1><p>Kainų data: {html.escape(data) or "nenurodyta"}. Šaltinis: LEA.</p>
{"".join(dalys)}</html>"""

pathlib.Path("site").mkdir(exist_ok=True)
pathlib.Path("site/index.html").write_text(puslapis, encoding="utf-8")
print("Atnaujinta:", viso, "degalinės")

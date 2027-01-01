"""Degalų kainos Šiaulių mieste ir Kužiuose (LEA duomenys, ena.lt).

Įdiegti:  pip install pandas openpyxl
Paleisti: python degalu_kainos.py            (atsisiunčia naujausią failą)
          python degalu_kainos.py DK.xlsx    (naudoja jau atsisiųstą failą)
"""
import io
import re
import sys
import urllib.request
from urllib.parse import urljoin

import pandas as pd

PUSLAPIS = "https://www.ena.lt/dk-pr-pr-duomenys/"


def atsisiusti(url):
    uzklausa = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(uzklausa, timeout=60) as atsakas:
        return atsakas.read()


def rasti_excel():
    html = atsisiusti(PUSLAPIS).decode("utf-8", "ignore")
    nuorodos = re.findall(r"""[^"'=\s?]*DK-(\d{4})\.xlsx""", html)
    pilnos = re.findall(r"""([^"'=\s?]*DK-\d{4}\.xlsx)""", html)
    if not pilnos:
        sys.exit("Excel nuorodos nerasta. Atsisiųskite failą iš " + PUSLAPIS)
    _, nuoroda = max(zip(nuorodos, pilnos))
    return urljoin(PUSLAPIS, nuoroda)


def nuskaityti(saltinis):
    lapai = pd.read_excel(saltinis, sheet_name=None, header=None)
    lenteles = []
    for lapas in lapai.values():
        for i in range(min(20, len(lapas))):
            antraste = [" ".join(str(x).split()) for x in lapas.iloc[i]]
            if any("savivald" in a.lower() for a in antraste):
                t = lapas.iloc[i + 1:].copy()
                t.columns = antraste
                lenteles.append(t.loc[:, t.columns != "nan"])
                break
    if not lenteles:
        sys.exit("Nepavyko rasti antraštės su stulpeliu „Savivaldybė“.")
    return pd.concat(lenteles, ignore_index=True)


def main():
    if len(sys.argv) > 1:
        saltinis = sys.argv[1]
    else:
        saltinis = io.BytesIO(atsisiusti(rasti_excel()))
    t = nuskaityti(saltinis)

    # Paliekame tik naujausią dieną
    datos_st = next((s for s in t.columns if "data" in s.lower()), None)
    if datos_st:
        datos = pd.to_datetime(t[datos_st], errors="coerce")
        t = t[datos == datos.max()]
        print(f"Kainų data: {datos.max():%Y-%m-%d}")

    tekstas = t.fillna("").astype(str).agg(" | ".join, axis=1).str.lower()
    sritys = {
        "KUŽIAI": tekstas.str.contains(r"kužių k|kužių mstl|kužiai|kužiuose"),
        "ŠIAULIŲ MIESTAS": tekstas.str.contains(r"šiaulių m\. sav|šiaulių miesto"),
    }

    for pavadinimas, filtras in sritys.items():
        r = t[filtras].drop(columns=[datos_st] if datos_st else [])
        print(f"\n=== {pavadinimas} ({len(r)} degalinės) ===")
        if r.empty:
            print("Nieko nerasta.")
            continue
        dyz = next((s for s in r.columns
                    if s.lower() == "d" or "dyzel" in s.lower()), None)
        if dyz:
            kaina = pd.to_numeric(
                r[dyz].astype(str).str.replace(",", "."), errors="coerce")
            r = r.loc[kaina.sort_values().index]
        print(r.fillna("-").to_string(index=False))


if __name__ == "__main__":
    main()

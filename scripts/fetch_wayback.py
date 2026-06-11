# -*- coding: utf-8 -*-
"""Refresca la lista de releases de Esri Wayback desde el config oficial.

Imprime el array JS `WAYBACK=[...]` listo para pegar en index.html
(y en dashboard-nacional.html si se agrega allí). Por defecto toma una
release mensual de los últimos ~12 meses.

Uso: python scripts/fetch_wayback.py [n_meses]
"""
import json
import sys
import urllib.request

CONFIG_URL = "https://s3-us-west-2.amazonaws.com/config.maptiles.arcgis.com/waybackconfig.json"


def main(n: int = 12) -> None:
    with urllib.request.urlopen(CONFIG_URL, timeout=30) as r:
        cfg = json.load(r)

    # (release_num, fecha 'YYYY-MM-DD') extraída del título
    rows = []
    for rel, meta in cfg.items():
        title = meta.get("itemTitle", "")
        # "World Imagery (Wayback 2026-05-28)"
        if "Wayback " in title:
            date = title.split("Wayback ")[-1].rstrip(")")
            rows.append((date, int(rel)))
    rows.sort(reverse=True)  # más reciente primero

    # una release por mes (la más reciente de cada mes)
    seen, picked = set(), []
    for date, rel in rows:
        ym = date[:7]
        if ym not in seen:
            seen.add(ym)
            picked.append((date, rel))
        if len(picked) >= n:
            break

    body = ",".join("{d:'%s',r:%d}" % (d, r) for d, r in picked)
    print(f"// {len(picked)} releases Wayback (config: {len(cfg)} totales)")
    print(f"var WAYBACK=[{body}];")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 12)

"""signals.json for Estado de las IBA: tonight's migration forecast per Spanish city.

The format is the sibling projects' contract
(https://github.com/Asensio94/estado-iba/blob/main/CONTRATO.md). Only the first night still to
come is sent, one signal per city; the hub turns the city name into its INE code.

The hubs present the signal as «tonight», so only tonight is ever sent: the night that starts on the local date
of the run (`tonight`). A city whose forecast does not cover tonight, or whose tonight has no level (outside the
migration seasons there is no threshold to rate a night against), sends nothing; a later night is never sent in
its place, because it would be read as tonight.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pandas as pd
from zoneinfo import ZoneInfo

PAGE = "https://asensio94.github.io/sub-nocte/"
LOCAL = ZoneInfo("Europe/Madrid")
NIGHT_TURNS_H = 6  # before 06:00 local the night still on is the one that started the evening before
LEVEL_ES = {"very high": "muy alta", "high": "alta", "moderate": "moderada", "low": "baja"}


def tonight(now: dt.datetime) -> dt.date:
    """The night a run at `now` announces: named after the local date on which it starts."""
    return (now.astimezone(LOCAL) - dt.timedelta(hours=NIGHT_TURNS_H)).date()


def build(fc: pd.DataFrame | None, night: dt.date, generated: dt.datetime) -> dict:
    signals = []
    if fc is not None and not fc.empty:
        nights = pd.to_datetime(fc["night"]).dt.date
        rows = fc[(fc["country"] == "ES") & (nights == night) & fc["level"].isin(list(LEVEL_ES))]
        for r in rows.itertuples(index=False):
            night = pd.Timestamp(r.night).date().isoformat()
            details = {"city": r.city}
            if pd.notna(r.lon) and pd.notna(r.lat):
                details["point"] = [round(float(r.lon), 4), round(float(r.lat), 4)]
            signals.append({
                "id": f"{r.city}-{night}", "kind": "migration", "date": night,
                "title": f"{r.city}: migración nocturna {LEVEL_ES[r.level]} prevista",
                "url": PAGE, "municipality_names": [r.city], "precision": "radar",
                "deadline": None, "status": r.level, "value": None, "details": details,
            })
    return {
        "source": "sub-nocte", "version": 1, "generated": generated.strftime("%Y-%m-%dT%H:%MZ"),
        "coverage": {"label": "Ciudades con radar meteorológico", "sites": [],
                     "note": "Previsión de paso de aves migratorias por la noche, a partir de radares y meteorología."},
        "signals": signals,
    }


def write(fc: pd.DataFrame | None, path: Path, now: dt.datetime | None = None) -> int:
    now = now or dt.datetime.now(dt.timezone.utc)
    doc = build(fc, tonight(now), now)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(doc["signals"])

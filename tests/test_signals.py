"""signals.json for Estado de las IBA: first night still to come, Spanish cities only."""
import datetime as dt

import pandas as pd

from subnocte import signals as S

NOW = dt.datetime(2026, 10, 15, 5, 30, tzinfo=dt.timezone.utc)


def _fc():
    rows = [("Madrid", "2026-10-14", "ES", "low", 40.4168, -3.7038),
            ("Madrid", "2026-10-15", "ES", "very high", 40.4168, -3.7038),
            ("Madrid", "2026-10-16", "ES", "high", 40.4168, -3.7038),
            ("Sevilla", "2026-10-15", "ES", "moderate", None, None),
            ("Lisboa", "2026-10-15", "PT", "high", 38.72, -9.14)]
    return pd.DataFrame(rows, columns=["city", "night", "country", "level", "lat", "lon"]).assign(
        night=lambda d: pd.to_datetime(d["night"]))


def test_tonight_in_spain():
    doc = S.build(_fc(), NOW.date(), NOW)
    assert doc["source"] == "sub-nocte" and doc["version"] == 1 and doc["generated"] == "2026-10-15T05:30Z"
    by = {s["id"]: s for s in doc["signals"]}
    assert set(by) == {"Madrid-2026-10-15", "Sevilla-2026-10-15"}
    m = by["Madrid-2026-10-15"]
    assert m["title"] == "Madrid: migración nocturna muy alta prevista" and m["status"] == "very high"
    assert m["municipality_names"] == ["Madrid"] and m["precision"] == "radar"
    assert m["details"] == {"city": "Madrid", "point": [-3.7038, 40.4168]}
    assert "point" not in by["Sevilla-2026-10-15"]["details"]  # the contract wants a point or nothing


def test_no_forecast_still_writes_a_valid_file(tmp_path):
    assert S.write(None, tmp_path / "signals.json", NOW) == 0
    assert '"signals": []' in (tmp_path / "signals.json").read_text(encoding="utf-8")


def test_off_season_sends_nothing():
    fc = _fc().assign(level="no threshold")
    fc.loc[fc["city"] == "Sevilla", "level"] = "low"
    assert [s["id"] for s in S.build(fc, NOW.date(), NOW)["signals"]] == ["Sevilla-2026-10-15"]
    assert S.build(_fc().assign(level="no threshold"), NOW.date(), NOW)["signals"] == []


def test_a_later_night_is_never_sent_as_tonight():
    # 28 February has no threshold yet; 1 March already has a high alert. Run on 28 February: nothing goes out.
    fc = pd.DataFrame([("Madrid", "2026-02-28", "ES", "no threshold", 40.4168, -3.7038),
                       ("Madrid", "2026-03-01", "ES", "high", 40.4168, -3.7038)],
                      columns=["city", "night", "country", "level", "lat", "lon"]).assign(
        night=lambda d: pd.to_datetime(d["night"]))
    run = dt.datetime(2026, 2, 28, 5, 20, tzinfo=dt.timezone.utc)
    assert S.build(fc, S.tonight(run), run)["signals"] == []
    # nor when tonight is simply missing from the forecast
    assert S.build(fc[fc["night"] == "2026-03-01"], S.tonight(run), run)["signals"] == []
    # the next morning, 1 March is tonight and goes out
    run = dt.datetime(2026, 3, 1, 5, 20, tzinfo=dt.timezone.utc)
    assert [s["id"] for s in S.build(fc, S.tonight(run), run)["signals"]] == ["Madrid-2026-03-01"]


def test_tonight_follows_the_local_clock():
    utc = dt.timezone.utc
    assert S.tonight(dt.datetime(2026, 12, 17, 5, 20, tzinfo=utc)) == dt.date(2026, 12, 17)   # 06:20 in Madrid
    assert S.tonight(dt.datetime(2026, 12, 17, 22, 43, tzinfo=utc)) == dt.date(2026, 12, 17)  # 23:43, same night
    assert S.tonight(dt.datetime(2026, 12, 16, 1, 14, tzinfo=utc)) == dt.date(2026, 12, 15)   # 02:14, still the 15th

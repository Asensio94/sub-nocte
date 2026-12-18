import datetime as dt

from subnocte import weather as Wx


class _Resp:
    status_code = 200

    def __init__(self, j):
        self._j = j

    def raise_for_status(self):
        pass

    def json(self):
        return self._j


def test_many_points_go_in_batches_and_keep_their_order(monkeypatch):
    calls = []

    def get(url, params, timeout):
        lats = params["latitude"].split(",")
        calls.append(len(lats))
        hourly = [{"hourly": {"time": ["2026-10-20T00:00"], "lat": [float(x)]}} for x in lats]
        return _Resp(hourly if len(lats) > 1 else hourly[0])

    monkeypatch.setattr(Wx.requests, "get", get)
    monkeypatch.setattr(Wx, "PAUSE_S", 0)
    lats = [40 + i / 100 for i in range(Wx.BATCH_POINTS + 1)]
    out = Wx.fetch_hourly_many(lats, [0.0] * len(lats), dt.date(2026, 10, 20), dt.date(2026, 10, 21))
    assert calls == [Wx.BATCH_POINTS, 1]   # the last point alone: Open-Meteo answers an object, not a list
    assert [round(f["lat"].iat[0], 2) for f in out] == [round(x, 2) for x in lats]


def test_forecast_uses_a_short_timeout_and_backoff(monkeypatch):
    from subnocte import forecast as P

    seen, slept = [], []
    answers = iter([Wx.requests.Timeout("no answer"), _Resp({"hourly": {"time": ["2026-10-20T00:00"]}})])

    def get(url, params, timeout):
        seen.append(timeout)
        a = next(answers)
        if isinstance(a, Exception):
            raise a
        return a

    monkeypatch.setattr(Wx.requests, "get", get)
    monkeypatch.setattr(Wx.time, "sleep", slept.append)
    out = P.fetch_forecast_many([40.0], [-3.7], days=1, log=lambda *_: None)
    assert len(out) == 1
    assert seen == [P.FORECAST_TIMEOUT_S] * 2 and slept[0] == P.FORECAST_BACKOFF_S


def test_the_archive_keeps_its_long_timeout(monkeypatch):
    seen = []

    def get(url, params, timeout):
        seen.append(timeout)
        return _Resp({"hourly": {"time": ["2026-10-20T00:00"]}})

    monkeypatch.setattr(Wx.requests, "get", get)
    Wx.fetch_hourly(40.0, -3.7, dt.date(2026, 10, 20), dt.date(2026, 10, 21))
    assert seen == [300]   # multi-year archive downloads are slow; only forecasts get the short timeout

import pandas as pd

from subnocte.history import drop_excluded


def test_drop_excluded_removes_filtered_aemet_nights_only():
    df = pd.DataFrame({
        "radar": ["esmad", "esmad", "esmad", "frtre", "ptprt"],
        "night": pd.to_datetime(["2019-04-01", "2021-01-24", "2021-01-25", "2019-04-01", "2019-04-01"]),
    })
    out = drop_excluded(df)
    assert list(zip(out["radar"], out["night"].dt.strftime("%Y-%m-%d"))) == [
        ("esmad", "2021-01-25"), ("frtre", "2019-04-01"), ("ptprt", "2019-04-01"),
    ]

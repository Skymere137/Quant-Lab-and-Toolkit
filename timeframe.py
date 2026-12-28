"""Change the timeframe of daily candle data (daily -> week, month, ...).

Input: a list of dicts or a DataFrame with open/high/low/close/volume and either
  - "timestamp" (epoch seconds), or
  - "date" (YYYY-MM-DD), as in the EODHD daily files.
An optional "adjusted_close" column is carried through (last value of the period).

Output candles use the same "timestamp" convention as the input: each new candle is
stamped with the timestamp of the FIRST trading day in its period, so a candle never
claims a day that has no data (holidays, weekends).

    from timeframe import ChangeTf

    weekly  = ChangeTf(daily_rows).to_week()                 # DataFrame
    monthly = ChangeTf(daily_rows).to_month().to_dict("records")
"""
import pandas as pd

OHLCV = ["open", "high", "low", "close", "volume"]


class ChangeTf:
    def __init__(self, data):
        self.df = self._prepare(data)

    # ---- input ------------------------------------------------------------
    @staticmethod
    def _prepare(data):
        df = pd.DataFrame(data).copy()
        if df.empty:
            raise ValueError("no candles given")

        missing = [c for c in OHLCV if c not in df.columns]
        if missing:
            raise ValueError(f"missing columns: {missing}")

        if "timestamp" in df.columns:
            ts = df["timestamp"].astype("int64")
            day = pd.to_datetime(ts, unit="s", utc=True).dt.tz_localize(None).dt.normalize()
        elif "date" in df.columns:
            day = pd.to_datetime(df["date"]).dt.normalize()
            # midnight UTC, like normalize_candles. Unit-agnostic: pandas 3 stores
            # datetimes as microseconds, pandas 2 as nanoseconds.
            ts = (day - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)
        else:
            raise ValueError('need a "timestamp" or "date" column')

        df["_ts"] = ts.values
        df["_day"] = day.values
        df = df.drop_duplicates("_day").sort_values("_day").reset_index(drop=True)
        return df

    # ---- core -------------------------------------------------------------
    def _group(self, key, drop_last=False):
        df = self.df
        agg = {
            "_ts": "first",          # stamp = first trading day's own timestamp
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
        }
        if "adjusted_close" in df.columns:
            agg["adjusted_close"] = "last"

        out = df.groupby(key, sort=True).agg(agg)
        out = out.rename(columns={"_ts": "timestamp"}).reset_index(drop=True)

        cols = ["timestamp", "open", "high", "low", "close", "volume"]
        if "adjusted_close" in out.columns:
            cols.append("adjusted_close")
        out = out[cols]

        if drop_last and len(out) > 1:
            out = out.iloc[:-1].reset_index(drop=True)
        return out

    # ---- public methods ---------------------------------------------------
    def to_week(self, week_start="MON", drop_last=False):
        """Weekly candles. week_start: 'MON' (default) or 'SUN'.
        Weeks are Mon-Sun, so a Mon-Fri trading week is one candle."""
        ends = {"MON": "W-SUN", "SUN": "W-SAT"}
        if week_start not in ends:
            raise ValueError("week_start must be 'MON' or 'SUN'")
        key = self.df["_day"].dt.to_period(ends[week_start])
        return self._group(key, drop_last)

    def to_month(self, drop_last=False):
        return self._group(self.df["_day"].dt.to_period("M"), drop_last)

    def to_quarter(self, drop_last=False):
        return self._group(self.df["_day"].dt.to_period("Q"), drop_last)

    def to_year(self, drop_last=False):
        return self._group(self.df["_day"].dt.to_period("Y"), drop_last)

    def to_n_days(self, n, drop_last=False):
        """Every n trading days become one candle (counts candles, not calendar days)."""
        if not isinstance(n, int) or n < 1:
            raise ValueError("n must be a positive integer")
        return self._group(self.df.index // n, drop_last)

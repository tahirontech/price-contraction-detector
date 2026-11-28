"""Price Contraction (VCP-style) daily market screener.

Replicates the exact mathematical logic of ``pine/price_contraction.pine``
across a customizable watchlist of BIST 30 and major US equities using
``yfinance`` and ``pandas``.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Iterable, List, Optional

import pandas as pd
import yfinance as yf

DEFAULT_WATCHLIST: List[str] = [
    # BIST 30
    "THYAO.IS",
    "ASELS.IS",
    "TUPRS.IS",
    "KCHOL.IS",
    "BIMAS.IS",
    "AKBNK.IS",
    "GARAN.IS",
    "ISCTR.IS",
    "EREGL.IS",
    "SISE.IS",
    # Major US Equities
    "AAPL",
    "NVDA",
    "MSFT",
    "META",
    "AMZN",
    "GOOGL",
    "TSLA",
    "AVGO",
    "AMD",
    "NFLX",
]

OUTPUT_COLUMNS: List[str] = [
    "Ticker",
    "Close",
    "Breakout_Trigger",
    "Stop_Low",
    "Contraction_Range_%",
]


@dataclass(frozen=True)
class ContractionSignal:
    """Detected price contraction setup for a single ticker."""

    ticker: str
    close: float
    breakout_trigger: float
    stop_low: float
    contraction_range_pct: float

    def to_dict(self) -> dict[str, object]:
        return {
            "Ticker": self.ticker,
            "Close": round(self.close, 2),
            "Breakout_Trigger": round(self.breakout_trigger, 2),
            "Stop_Low": round(self.stop_low, 2),
            "Contraction_Range_%": round(self.contraction_range_pct, 2),
        }


def flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Safely flatten MultiIndex columns returned by yfinance."""
    if df.empty:
        return df

    cleaned = df.copy()
    if isinstance(cleaned.columns, pd.MultiIndex):
        ohlcv_fields = {"Open", "High", "Low", "Close", "Adj Close", "Volume"}
        level_0 = set(cleaned.columns.get_level_values(0))
        if ohlcv_fields.intersection(level_0):
            cleaned.columns = cleaned.columns.get_level_values(0)
        else:
            cleaned.columns = cleaned.columns.get_level_values(-1)

    cleaned = cleaned.loc[:, ~cleaned.columns.duplicated()]
    return cleaned


def fetch_daily_ohlc(ticker: str, period: str = "6mo", interval: str = "1d") -> pd.DataFrame:
    """Download daily OHLC data for a single ticker."""
    df = yf.download(
        tickers=ticker,
        period=period,
        interval=interval,
        auto_adjust=False,
        progress=False,
        threads=False,
    )
    if df is None or df.empty:
        return pd.DataFrame()

    df = flatten_columns(df)
    required = {"High", "Low", "Close"}
    if not required.issubset(df.columns):
        return pd.DataFrame()

    return df.dropna(subset=["High", "Low", "Close"])


def evaluate_contraction(
    ticker: str,
    df: pd.DataFrame,
    use_sma50: bool = True,
) -> Optional[ContractionSignal]:
    """Evaluate the Pine Script Price Contraction condition on the latest bar.

    Conditions:
        - last3_high < prev10_high
        - last3_low  > prev10_low
        - latest_close > latest_sma50 (when ``use_sma50=True``)
    """
    min_bars = 50 if use_sma50 else 13
    if len(df) < min_bars:
        return None

    data = df.copy()
    data["SMA50"] = data["Close"].rolling(window=50).mean()

    last3_high = float(data["High"].iloc[-3:].max())
    last3_low = float(data["Low"].iloc[-3:].min())
    prev10_high = float(data["High"].iloc[-13:-3].max())
    prev10_low = float(data["Low"].iloc[-13:-3].min())

    latest_close = float(data["Close"].iloc[-1])
    latest_sma50 = float(data["SMA50"].iloc[-1])

    if use_sma50:
        if pd.isna(latest_sma50):
            return None
        trend_ok = latest_close > latest_sma50
    else:
        trend_ok = True

    is_contraction = (last3_high < prev10_high) and (last3_low > prev10_low) and trend_ok
    if not is_contraction or last3_low <= 0:
        return None

    contraction_range_pct = ((last3_high - last3_low) / last3_low) * 100.0
    return ContractionSignal(
        ticker=ticker,
        close=latest_close,
        breakout_trigger=last3_high,
        stop_low=last3_low,
        contraction_range_pct=contraction_range_pct,
    )


def screen_watchlist(
    tickers: Iterable[str],
    use_sma50: bool = True,
    period: str = "6mo",
    interval: str = "1d",
) -> pd.DataFrame:
    """Scan all tickers in the watchlist and return matching contraction signals."""
    signals: List[dict[str, object]] = []

    for ticker in tickers:
        try:
            df = fetch_daily_ohlc(ticker, period=period, interval=interval)
            if df.empty:
                continue
            signal = evaluate_contraction(ticker, df, use_sma50=use_sma50)
            if signal is not None:
                signals.append(signal.to_dict())
        except Exception as exc:
            print(f"[WARN] Failed to process {ticker}: {exc}")

    if not signals:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    result_df = pd.DataFrame(signals, columns=OUTPUT_COLUMNS)
    return result_df.sort_values(by="Contraction_Range_%", ascending=True).reset_index(drop=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Screen BIST 30 and major US equities for VCP-style price contractions."
    )
    parser.add_argument(
        "--tickers",
        nargs="+",
        default=DEFAULT_WATCHLIST,
        help="Space-separated list of ticker symbols to scan (defaults to BIST 30 + US watchlist).",
    )
    parser.add_argument(
        "--no-sma50",
        action="store_true",
        help="Disable the Close > SMA 50 trend filter.",
    )
    parser.add_argument(
        "--export-csv",
        action="store_true",
        help="Export detected signals to contraction_signals.csv.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    use_sma50 = not args.no_sma50

    print(
        f"Scanning {len(args.tickers)} tickers "
        f"(period=6mo, interval=1d, use_sma50={use_sma50})..."
    )
    results = screen_watchlist(args.tickers, use_sma50=use_sma50)

    if results.empty:
        print("\nNo price contraction signals detected on the latest daily bar.")
    else:
        print("\nDetected Price Contraction Signals:")
        print(results.to_string(index=False))

    if args.export_csv:
        output_file = "contraction_signals.csv"
        results.to_csv(output_file, index=False)
        print(f"\nExported {len(results)} signal(s) to {output_file}.")


if __name__ == "__main__":
    main()

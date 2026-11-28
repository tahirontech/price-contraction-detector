# Price Contraction Detector

A quantitative price-action toolkit for detecting tight volatility contractions (VCP-style consolidations) within active uptrends, delivered as a matching **TradingView Pine Script v5** indicator and a **Python** daily market screener.

![TradingView Chart Preview](assets/preview.png)

## Hypothesis

Volatility Contraction Patterns (VCP) and tight inside-range consolidations occur when overhead supply dries up inside an existing uptrend. As price compresses into a narrower 3-bar range strictly nested inside the preceding 10-bar range above the 50-day Simple Moving Average, directional energy builds—offering a clearly defined **breakout trigger** (`last3_high`) and tight **invalidation / stop level** (`last3_low`).

## Mathematical Formulation

A bar $t$ is flagged as a **Price Contraction** if and only if all three conditions hold simultaneously:

1. **Upper Range Compression (Lower Highs vs. Prior 10-Bar Window):**

$$\max(H_{t-2}, H_{t-1}, H_t) < \max(H_{t-12}, \dots, H_{t-3})$$

2. **Lower Range Compression (Higher Lows vs. Prior 10-Bar Window):**

$$\min(L_{t-2}, L_{t-1}, L_t) > \min(L_{t-12}, \dots, L_{t-3})$$

3. **Uptrend Regime Filter (Optional, Enabled by Default):**

$$\text{Close}_t > \text{SMA}_{50}(t)$$

When a contraction is detected, the screener reports:
- **Breakout Trigger:** $\max(H_{t-2}, H_{t-1}, H_t)$
- **Stop Low:** $\min(L_{t-2}, L_{t-1}, L_t)$
- **Contraction Range (%):**

$$\text{Contraction Range \%} = \frac{\text{Breakout Trigger} - \text{Stop Low}}{\text{Stop Low}} \times 100$$

## Repository Structure

```text
price-contraction-detector/
├── assets/
│   └── .gitkeep                 # Place TradingView preview.png here
├── pine/
│   └── price_contraction.pine   # TradingView Pine Script v5 indicator
├── python/
│   └── screener.py              # BIST 30 & US daily market screener
├── .gitignore
├── LICENSE                      # Mozilla Public License 2.0 (MPL-2.0)
├── README.md
└── requirements.txt
```

## Usage

### 1. TradingView Indicator (Pine Script v5)

1. Open [TradingView](https://www.tradingview.com/) and launch the **Pine Editor** at the bottom of your chart.
2. Copy the contents of [`pine/price_contraction.pine`](pine/price_contraction.pine) and paste it into the editor.
3. Click **Save**, then click **Add to chart**.
4. Configure optional settings in the indicator inputs:
   - **Show Contraction Dots**: Toggle dot markers below qualifying bars.
   - **Only Above SMA 50**: Enable or disable the 50-period SMA trend filter.
   - **Dot Color**: Customize marker color.
   - **Show Last X Bars Only**: Limit visual markers to the most recent `X` bars (default `75`).

### 2. Python Market Screener

Install dependencies (Python 3.10+ recommended):

```bash
pip install -r requirements.txt
```

Run the screener on the default BIST 30 and major US equities watchlist:

```bash
python python/screener.py
```

Export detected signals to `contraction_signals.csv`:

```bash
python python/screener.py --export-csv
```

Additional CLI options:

```bash
# Disable the SMA 50 trend filter
python python/screener.py --no-sma50

# Scan a custom list of tickers
python python/screener.py --tickers THYAO.IS ASELS.IS AAPL NVDA MSFT
```

## License

This project is licensed under the **Mozilla Public License 2.0 (MPL-2.0)**. See the [LICENSE](LICENSE) file for full details.

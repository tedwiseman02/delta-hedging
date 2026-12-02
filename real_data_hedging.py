"""
Delta-hedging on REAL stock prices
----------------------------------
Takes real daily prices, and for every possible one-year window asks:
"If I had sold an at-the-money call at the start of that window and
delta-hedged it daily, how would I have done?"

Needs delta_hedging.py in the same folder.

Run:   python real_data_hedging.py            (downloads real prices)
       python real_data_hedging.py --demo     (fake data, for testing only)
"""
import argparse

import matplotlib.pyplot as plt
import numpy as np

from delta_hedging import Market, bs_call, hedge_pnl, simulate_paths

TICKERS = ["AAPL", "TSLA", "AZN.L"]   # change freely: any Yahoo Finance ticker
START = "2017-01-01"
DAYS = 252                            # trading days in a year
STRIDE = 5                            # start a new window every 5 days (speed)


# ----------------------------------------------------------------------------
# 1. Get prices
# ----------------------------------------------------------------------------
def load_prices(tickers, start, demo=False):
    """Return {ticker: numpy array of daily closing prices}."""
    if demo:  # fake data so the code can be tested without internet
        rng = np.random.default_rng(0)
        return {t: 100 * np.exp(np.cumsum(rng.normal(0.0004, 0.015 + 0.005 * i, 1800)))
                for i, t in enumerate(tickers)}
    import yfinance as yf
    prices = {}
    for t in tickers:
        px = yf.download(t, start=start, auto_adjust=True, progress=False)["Close"]
        prices[t] = px.squeeze().dropna().to_numpy()
        print(f"  {t}: {len(prices[t])} days downloaded")
    return prices


# ----------------------------------------------------------------------------
# 2. Hedge every one-year window
# ----------------------------------------------------------------------------
def rolling_hedge(prices, every=1, cost=0.0):
    """
    For each window: price the option using the PAST year's volatility (our
    stand-in for implied vol, since free data has none), then hedge through
    the NEXT year of real prices.

    Returns rows of: [P&L as % of premium, priced vol, realised vol].
    """
    log_ret = np.diff(np.log(prices))
    rows = []
    for i in range(DAYS, len(prices) - DAYS, STRIDE):
        path = prices[i : i + DAYS + 1]
        priced_vol = log_ret[i - DAYS : i].std() * np.sqrt(DAYS)
        realised_vol = log_ret[i : i + DAYS].std() * np.sqrt(DAYS)

        m = Market(S0=100.0, K=100.0, sigma=priced_vol, steps=DAYS, n_paths=1)
        scaled = (100.0 * path / path[0])[None, :]          # start every window at 100
        pnl = hedge_pnl(scaled, m, every, cost)[0]
        premium = bs_call(m.S0, m.K, m.T, m.r, m.sigma)
        rows.append((pnl / premium * 100, priced_vol, realised_vol))
    return np.array(rows)


# ----------------------------------------------------------------------------
# 3. Run, report, plot
# ----------------------------------------------------------------------------
def main(demo=False):
    print("Loading prices...")
    prices = load_prices(TICKERS, START, demo)

    # Reference: how tight was the simulated daily hedge, as % of premium?
    m = Market()
    sim = hedge_pnl(simulate_paths(m, m.sigma), m, every=1)
    sim_std = sim.std() / bs_call(m.S0, m.K, m.T, m.r, m.sigma) * 100
    print(f"\nSimulated daily-hedge std dev: {sim_std:.1f}% of premium\n")

    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.25, "font.size": 10})
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    colors = ["#2471a3", "#c0392b", "#27ae60", "#e67e22", "#8e44ad"]

    print(f"{'Ticker':8s}{'Windows':>9s}{'Mean P&L':>11s}{'Std dev':>10s}{'Worst':>9s}"
          f"{'Vol-gap R²':>12s}")
    for (ticker, px), c in zip(prices.items(), colors):
        res = rolling_hedge(px)
        pnl, priced, realised = res[:, 0], res[:, 1], res[:, 2]
        r2 = np.corrcoef(realised - priced, pnl)[0, 1] ** 2   # share of P&L explained by vol gap
        print(f"{ticker:8s}{len(pnl):>9d}{pnl.mean():>+10.1f}%{pnl.std():>9.1f}%"
              f"{pnl.min():>8.0f}%{r2:>11.0%}")
        ax[0].hist(pnl, bins=40, alpha=0.55, color=c, label=ticker)
        ax[1].scatter((realised - priced) * 100, pnl, s=8, alpha=0.5, color=c, label=ticker)

    ax[0].axvline(0, color="black", lw=0.8)
    ax[0].set(title="Real-data hedging P&L (daily hedge, all 1-year windows)",
              xlabel="P&L as % of option premium", ylabel="Number of windows")
    ax[0].legend()

    ax[1].axhline(0, color="black", lw=0.8)
    ax[1].axvline(0, color="grey", ls=":")
    ax[1].set(title="P&L is driven by realised minus priced volatility",
              xlabel="Realised vol minus priced vol (percentage points)",
              ylabel="P&L as % of option premium")
    ax[1].legend()

    fig.tight_layout()
    fig.savefig("real_data_results.png", dpi=160)
    print("\nSaved real_data_results.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="use fake data (testing only)")
    main(parser.parse_args().demo)

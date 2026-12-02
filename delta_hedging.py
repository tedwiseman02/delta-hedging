"""
Delta-hedging simulation
------------------------
Sell a European call, hedge it with the underlying stock, and measure how well
the hedge works. Three experiments:

  1. Hedging frequency  -> how does the P&L distribution change?
  2. Transaction costs  -> why can't we just hedge every second?
  3. Volatility mismatch -> what if the market's volatility estimate is wrong?

Run:  python delta_hedging.py
"""
from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import norm


# ----------------------------------------------------------------------------
# 1. Parameters: one place to change everything
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Market:
    S0: float = 100.0      # starting stock price
    K: float = 100.0       # option strike (at-the-money)
    T: float = 1.0         # years to expiry
    r: float = 0.03        # risk-free rate
    sigma: float = 0.20    # volatility used to PRICE and HEDGE the option
    steps: int = 252       # trading days in the year
    n_paths: int = 5_000   # number of simulated futures


# ----------------------------------------------------------------------------
# 2. Black-Scholes: price and delta of a call
# ----------------------------------------------------------------------------
def d1(S, K, tau, r, sigma):
    return (np.log(S / K) + (r + 0.5 * sigma**2) * tau) / (sigma * np.sqrt(tau))


def bs_call(S, K, tau, r, sigma):
    D1 = d1(S, K, tau, r, sigma)
    return S * norm.cdf(D1) - K * np.exp(-r * tau) * norm.cdf(D1 - sigma * np.sqrt(tau))


def bs_delta(S, K, tau, r, sigma):
    return norm.cdf(d1(S, K, tau, r, sigma))


# ----------------------------------------------------------------------------
# 3. Simulate stock prices (geometric Brownian motion)
# ----------------------------------------------------------------------------
def simulate_paths(m: Market, true_vol: float, seed: int = 42) -> np.ndarray:
    """Return an array of shape (n_paths, steps + 1) of stock prices."""
    rng = np.random.default_rng(seed)
    dt = m.T / m.steps
    z = rng.standard_normal((m.n_paths, m.steps))
    log_returns = (m.r - 0.5 * true_vol**2) * dt + true_vol * np.sqrt(dt) * z
    log_paths = np.concatenate(
        [np.zeros((m.n_paths, 1)), np.cumsum(log_returns, axis=1)], axis=1
    )
    return m.S0 * np.exp(log_paths)


# ----------------------------------------------------------------------------
# 4. The hedging engine
# ----------------------------------------------------------------------------
def hedge_pnl(paths: np.ndarray, m: Market, every: int, cost: float = 0.0) -> np.ndarray:
    """
    Sell one call at its Black-Scholes price, then delta-hedge it.

    every : rebalance every `every` trading days (1 = daily, 5 = weekly, ...)
    cost  : proportional trading cost (0.0005 = 5 basis points of value traded)

    Returns the final profit or loss on each path (the "hedging error").
    """
    dt = m.T / m.steps
    times = np.arange(m.steps + 1) * dt
    rebalance_days = np.arange(0, m.steps, every)  # never rebalance at expiry

    # Day 0: collect the premium, buy `delta` shares with it.
    premium = bs_call(m.S0, m.K, m.T, m.r, m.sigma)
    position = bs_delta(paths[:, 0], m.K, m.T, m.r, m.sigma)
    cash = premium - position * paths[:, 0] - cost * np.abs(position) * paths[:, 0]
    last_t = 0.0

    # Later rebalances: cash grows at r, then we trade to the new delta.
    for i in rebalance_days[1:]:
        cash *= np.exp(m.r * (times[i] - last_t))
        new_position = bs_delta(paths[:, i], m.K, m.T - times[i], m.r, m.sigma)
        trade = new_position - position
        cash -= trade * paths[:, i] + cost * np.abs(trade) * paths[:, i]
        position, last_t = new_position, times[i]

    # Expiry: cash grows to the end, sell the shares, pay the option holder.
    cash *= np.exp(m.r * (m.T - last_t))
    payoff = np.maximum(paths[:, -1] - m.K, 0.0)
    return cash + position * paths[:, -1] - payoff


# ----------------------------------------------------------------------------
# 5. Experiments
# ----------------------------------------------------------------------------
def main():
    m = Market()
    paths = simulate_paths(m, true_vol=m.sigma)
    premium = bs_call(m.S0, m.K, m.T, m.r, m.sigma)
    print(f"Option premium (Black-Scholes): {premium:.2f}\n")

    # Experiment 1: hedging frequency -------------------------------------
    schedules = {"Monthly (21d)": 21, "Weekly (5d)": 5, "Daily (1d)": 1}
    pnl_by_freq = {name: hedge_pnl(paths, m, k) for name, k in schedules.items()}
    print("Experiment 1: hedging frequency (no costs)")
    for name, pnl in pnl_by_freq.items():
        print(f"  {name:14s} mean {pnl.mean():+.3f}   std dev {pnl.std():.3f}")

    # Experiment 2: costs vs frequency ------------------------------------
    freqs = np.array([1, 2, 5, 10, 21, 63])
    cost_rate = 0.0005  # 5 bps
    std_free = [hedge_pnl(paths, m, k).std() for k in freqs]
    mean_cost = [hedge_pnl(paths, m, k, cost_rate).mean() for k in freqs]
    print("\nExperiment 2: rebalance every k days, with 5 bps costs")
    for k, s, mc in zip(freqs, std_free, mean_cost):
        print(f"  every {k:2d}d   std dev {s:.3f}   mean P&L after costs {mc:+.3f}")

    # Experiment 3: volatility mismatch -----------------------------------
    realised = np.linspace(0.10, 0.30, 9)
    mean_pnl = np.array(
        [hedge_pnl(simulate_paths(m, v), m, every=1).mean() for v in realised]
    )
    print("\nExperiment 3: sold at 20% vol, realised vol varies")
    for v, p in zip(realised, mean_pnl):
        print(f"  realised {v:.0%}   mean P&L {p:+.2f}")

    # ------------------------------------------------------------------ plots
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.25, "font.size": 10})
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
    colors = ["#c0392b", "#e67e22", "#2471a3"]

    for (name, pnl), c in zip(pnl_by_freq.items(), colors):
        ax[0].hist(pnl, bins=60, range=(-6, 6), alpha=0.6, color=c, label=name)
    ax[0].set(title="1. More frequent hedging = tighter P&L",
              xlabel="Hedging P&L per option ($)", ylabel="Number of paths")
    ax[0].legend()

    ax[1].plot(freqs, std_free, "o-", color="#2471a3", label="Risk left (std dev)")
    ax[1].set(title="2. Hedge less often: more risk, lower cost",
              xlabel="Rebalance every k days", ylabel="Std dev of P&L ($)")
    ax2 = ax[1].twinx()
    ax2.plot(freqs, mean_cost, "s--", color="#c0392b", label="Mean P&L after costs")
    ax2.set_ylabel("Mean P&L after 5 bps costs ($)")
    ax2.spines["right"].set_visible(True)
    ax2.grid(False)
    ax[1].legend(loc="upper left")
    ax2.legend(loc="lower right")

    ax[2].plot(realised * 100, mean_pnl, "o-", color="#27ae60")
    ax[2].axhline(0, color="black", lw=0.8)
    ax[2].axvline(m.sigma * 100, color="grey", ls=":", label="Vol we sold at (20%)")
    ax[2].set(title="3. Wrong vol estimate = profit or loss",
              xlabel="Realised volatility (%)", ylabel="Mean P&L per option ($)")
    ax[2].legend()

    fig.suptitle("Delta-hedging a short call: what actually drives the P&L",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig("delta_hedging_results.png", dpi=160)
    print("\nSaved delta_hedging_results.png")


if __name__ == "__main__":
    main()

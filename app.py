"""
Interactive demo: delta-hedging a short call.
Run locally:  streamlit run app.py
"""
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from delta_hedging import Market, bs_call, hedge_pnl, simulate_paths

st.set_page_config(page_title="Delta-Hedging Simulator", layout="wide")
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 10})

FREQS = [1, 2, 5, 10, 21, 63]


# ----------------------------------------------------------------------------
# Cached computation: Streamlit re-runs this script on every slider move, so we
# remember results for settings we have already calculated.
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def run(priced_vol: float, realised_vol: float, every: int, cost: float, n_paths: int):
    m = Market(sigma=priced_vol, n_paths=n_paths)
    paths = simulate_paths(m, true_vol=realised_vol)
    return hedge_pnl(paths, m, every, cost)


@st.cache_data(show_spinner=False)
def risk_by_frequency(priced_vol: float, realised_vol: float, cost: float, n_paths: int):
    return [run(priced_vol, realised_vol, k, cost, n_paths) for k in FREQS]


# ----------------------------------------------------------------------------
# Sidebar controls
# ----------------------------------------------------------------------------
st.title("Delta-Hedging Simulator")
st.caption("Sell a one-year at-the-money call, hedge it with the stock, and see how "
           "the profit and loss behaves across thousands of simulated years.")

with st.sidebar:
    st.header("Settings")
    priced_vol = st.slider("Volatility the option is priced at (%)", 10, 60, 20) / 100
    realised_vol = st.slider("Volatility the stock actually has (%)", 10, 60, 20) / 100
    every = st.select_slider("Rebalance the hedge every (trading days)", FREQS, value=1)
    cost_bps = st.slider("Trading cost (basis points of value traded)", 0, 20, 0)
    n_paths = st.select_slider("Simulated years", [500, 1000, 2000, 5000], value=2000)

cost = cost_bps / 10_000
m = Market(sigma=priced_vol)
premium = bs_call(m.S0, m.K, m.T, m.r, priced_vol)
pnl = run(priced_vol, realised_vol, every, cost, n_paths)

# ----------------------------------------------------------------------------
# Headline numbers
# ----------------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Premium collected", f"${premium:.2f}")
c2.metric("Average P&L", f"${pnl.mean():+.2f}")
c3.metric("Spread of outcomes (std dev)", f"${pnl.std():.2f}")
c4.metric("Worst 5% of years lose more than", f"${-np.percentile(pnl, 5):.2f}")

if realised_vol > priced_vol:
    st.warning("The stock is **more volatile** than the option was priced for, "
               "so the seller loses money on average.")
elif realised_vol < priced_vol:
    st.success("The stock is **less volatile** than the option was priced for, "
               "so the seller makes money on average.")

# ----------------------------------------------------------------------------
# Charts
# ----------------------------------------------------------------------------
left, right = st.columns(2)

with left:
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.hist(pnl, bins=60, color="#2471a3", alpha=0.85)
    ax.axvline(0, color="black", lw=1)
    ax.axvline(pnl.mean(), color="#c0392b", ls="--", label=f"Average ${pnl.mean():+.2f}")
    ax.set(title="Profit or loss across simulated years",
           xlabel="P&L per option ($)", ylabel="Number of years")
    ax.legend()
    st.pyplot(fig)

with right:
    outcomes = risk_by_frequency(priced_vol, realised_vol, cost, n_paths)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(FREQS, [o.std() for o in outcomes], "o-", color="#2471a3", label="Risk (std dev)")
    ax.set(title="Hedging less often leaves more risk",
           xlabel="Rebalance every k days", ylabel="Std dev of P&L ($)")
    ax2 = ax.twinx()
    ax2.plot(FREQS, [o.mean() for o in outcomes], "s--", color="#c0392b", label="Average P&L")
    ax2.set_ylabel("Average P&L ($)")
    ax2.spines["right"].set_visible(True)
    ax2.grid(False)
    ax.legend(loc="upper left")
    ax2.legend(loc="lower right")
    st.pyplot(fig)

with st.expander("What am I looking at?"):
    st.markdown("""
**The trade.** You sell a call option and collect a premium. To protect yourself you hold
some of the stock, the amount given by the option's *delta*, and adjust it as the price moves.

**Try this:**
- Set both volatilities equal and hedge daily. Outcomes cluster near zero: the hedge works.
- Hedge monthly instead. The spread widens. Less frequent hedging leaves more risk.
- Add trading costs. Frequent hedging now loses money on average, so there's a trade-off.
- Make the real volatility higher than the priced one. The seller loses, whichever way the stock moves.

**Limitations.** Prices follow a smooth random model with constant volatility, there are no
price jumps, and costs are a flat percentage. Real markets are messier.
""")

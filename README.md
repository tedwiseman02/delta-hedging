# Delta-Hedging a Short Call: Simulation and Real-Data Test

**Live demo:** https://delta-hedging-xxnqfbappfw3shigwbcscr5.streamlit.app/

If you sell an option and hedge it with the stock, how well does the hedge work, what does it cost, and what actually drives your profit or loss?

This project answers that in three experiments on simulated prices, then tests the same strategy on real stock prices.

![Results](delta_hedging_results.png)

## The setup

- Sell a one-year, at-the-money European call (S = K = 100, r = 3%) priced with Black-Scholes at 20% volatility. Premium: **$9.41**.
- Hedge by holding `delta` shares, rebalanced on a schedule. Cash earns the risk-free rate.
- At expiry, sell the shares, pay the option holder, and record the profit or loss (the *hedging error*). A perfect hedge gives exactly zero.
- Prices follow geometric Brownian motion. 5,000 simulated years per experiment.

## Results (simulation)

**1. Hedging more often shrinks the risk.** Standard deviation of P&L per option, no costs:

| Rebalance | Std dev |
|---|---|
| Monthly | $1.92 |
| Weekly | $0.95 |
| Daily | $0.44 |

The error falls roughly with the square root of the number of hedges.

**2. Costs create a trade-off.** With a 5 basis point cost per trade, daily hedging loses $0.28 per option on average, hedging every 21 days loses $0.04, and hedging every 63 days roughly breaks even but carries a std dev of $3.29. Hedging "as often as possible" is not optimal.

**3. Volatility mismatch drives the P&L.** Selling at 20% volatility and hedging daily, the average P&L is about +$4.0 if the stock's real volatility is 10%, zero at 20%, and about -$4.0 at 30%. The result is close to linear, and it does not depend on the direction of the stock.

## Real-data test

[FILL IN after running `real_data_hedging.py`: one short paragraph. Which stocks, which dates, how the spread of daily-hedge P&L compared with the simulated 4.7% of premium, and which stock hedged worst. Paste the real results table and chart here. Delete this section if you do not run it.]

Option prices are not available in free data, so each option is priced using the previous year's realised volatility as a stand-in for implied volatility.

## Limitations

- Constant volatility and smooth price paths: no jumps, no volatility smile.
- Costs are a flat percentage of value traded, with no bid/ask spread or market impact.
- In the simulation, prices come from the same model used for pricing, so it tests the hedge, not the model.
- Real-data windows overlap, so results from neighbouring windows are not independent.

## Run it

```bash
pip install -r requirements.txt
python delta_hedging.py          # the three experiments, saves delta_hedging_results.png
python real_data_hedging.py      # real stock prices (needs internet)
streamlit run app.py             # interactive demo
```

## Files

| File | What it does |
|---|---|
| `delta_hedging.py` | Black-Scholes, price simulation, hedging engine, three experiments |
| `real_data_hedging.py` | Rolling one-year hedges on real prices |
| `app.py` | Interactive Streamlit demo |

## Related projects

- [Black-Scholes Options Pricing & Greeks Model](FILL IN: GitHub link): the pricing and delta used here
- [Equity Risk & Monte Carlo Simulation Tool](FILL IN: GitHub link): the simulation approach used here
- [Volatility Forecasting](FILL IN: GitHub link): which method best predicts next month's volatility, since this project shows that volatility drives the result

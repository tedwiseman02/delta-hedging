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

I ran the same daily-hedged short call on about ten years of real daily prices (from 2017) for Apple, Tesla and AstraZeneca (AZN.L), using every one-year window (a new window every 5 days, about 400 per stock). Free data has no option prices, so each option is priced using the previous year's realised volatility, then hedged through the following year's actual prices.

![Real-data results](real_data_results.png)

| Stock | Windows | Mean P&L | Std dev | Worst | Vol-gap R² |
|---|---|---|---|---|---|
| AAPL | 398 | -10.3% | 33.7% | -110% | 82% |
| TSLA | 398 | -3.7% | 35.5% | -150% | 64% |
| AZN.L | 401 | -5.0% | 20.7% | -73% | 88% |

All P&L figures are as a percentage of the option premium.

**Findings**
- Real outcomes are far more spread out than the simulation. The standard deviation is 21-36% of the premium, against 4.7% for the simulated daily hedge.
- Most of that spread comes from volatility, not from the mechanics of hedging. The gap between realised and priced volatility explains 64-88% of the variation in P&L (R²), consistent with the simulated result that P&L depends on realised against priced volatility.
- The average P&L is negative for all three stocks. In this sample, the following year's volatility was typically higher than the previous year's, which includes the 2020 crash. The windows overlap and cover only about ten years, so the averages are indicative, not precise.
  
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

- [Black-Scholes Options Pricing & Greeks Model](https://github.com/tedwiseman02/options-pricing-model): the pricing and delta approach this project builds on
- [Equity Risk & Monte Carlo Simulation Tool](https://github.com/tedwiseman02/python-quant-finance-project): the simulation approach this project builds on
- - [Volatility Forecasting](https://github.com/tedwiseman02/volatility-forecasting): tests which method best predicts next month's volatility, since this project shows volatility drives the result

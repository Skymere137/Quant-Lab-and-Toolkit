from portfolio_manager.correlation_graph import CorrGraph, get_data_from
from backtestingEnv.dataframes import EstablishDataframe
from annie_reqs import portfolio_reqs, data_reqs
import math

def get_positions():
    return portfolio_reqs.get_portfolio()

# Calculate for theoretical portfolio
def create_hologram_portfolio(tickers, max_value=1000):
    portfolio = []
    for t in tickers:
        data = data_reqs.get_data(t, "1d")
        price = data[-1]["close"]
        if price > max_value:
            continue
        shares = (max_value // price)
        portfolio.append([t, price, shares])

    total_exposure = 0
    positions = list()
    for n in portfolio:
        e = (n[1] * n[2])
        total_exposure += e
        positions.append([n[0], e])
    for p in positions:
        print((p[1]/total_exposure) * 100)

    return positions


def calculate_holographic_risk(tickers):

    portfolio = create_hologram_portfolio(tickers)
    tickers = [x[0] for x in portfolio]
    print(portfolio)
    data = get_data_from(tickers,tf="1d")
    daily_returns = {}
    annual_returns_std = {}

    for key, value in data.items():
        val = EstablishDataframe(value).data
        if val.empty:
            print(key)
            continue
        val = val.dropna(subset=["returns"])
        daily_returns[key] = round(val["returns"].std(), 3)
        annual_returns_std[key] = (round(val["returns"].std(), 3) * (252 ** 0.5))

    total_values = {tick[0]: tick[1]for tick in portfolio}
    risk_and_vol = {}
    for key, value in annual_returns_std.items():

        risk_and_vol[key] = total_values[key] * value

    return daily_returns, annual_returns_std, risk_and_vol


# Calculate for active portfolo
def calculate_total_exposure():
    portfolio = get_positions()
    # if to_append:
    #     for key, value in to_append.items():
    print(portfolio)
    total_exposure = 0
    positions = list()
    for n in portfolio:
        e = (n[2] * n[8])
        total_exposure += e
        positions.append([n[1], e])

    for p in positions:
        print((p[1]/total_exposure) * 100)

    return positions


def calculate_risk(hologram=False):

    portfolio = calculate_total_exposure()
    tickers = [x[0] for x in portfolio]
    print(portfolio)
    data = get_data_from(tickers,tf="1d")
    daily_returns = {}
    annual_returns_std = {}

    for key, value in data.items():
        val = EstablishDataframe(value).data
        if val.empty:
            print(key)
            continue
        val = val.dropna(subset=["returns"])
        daily_returns[key] = round(val["returns"].std(), 3)
        annual_returns_std[key] = (round(val["returns"].std(), 3) * (252 ** 0.5))

    total_values = {tick[0]: tick[1]for tick in portfolio}
    risk_and_vol = {}
    for key, value in annual_returns_std.items():

        risk_and_vol[key] = total_values[key] * value

    return daily_returns, annual_returns_std, risk_and_vol



    

import os
import sys
import json
import random
import pandas as pd
import numpy as np
import asyncio
import websockets
import logging
from pathlib import Path
from datetime import datetime
from backtestingEnv import backtesting
from strategies import MvAvgCrossover
import matplotlib.pyplot as plt
from backtestingEnv.dataframes import EstablishDataframe
from strategies import MvAvgCrossover
from backtestingEnv import backtesting
from annie_reqs import data_reqs
from backtestingEnv import charting
from strategies import VwapReversion
from annie_reqs import data_reqs, portfolio_reqs as ptr
from data_core import data, data_operators
from data_core.data import get_output_path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

# Starting out let's set up a simple dataframe with some data from Annie

# Right away the first thing I notice is that the data is not aligned so we will need a function that makes all api requests.

# (Requests to the data API is handled by Annie so this will have to be an annie function)Done

# Annie now has functionality that makes requests for data from eod api and appends said data to market database. Though further testing is required there is a problem that persists.
# With only 100000 api calls a day a system to regularly call and append all data for 2 separate databases of the same data is difficult.
# Likely a new system architecture will be required for this to work better, however using one db is not possible at the moment so a dynamic system within annie is necessary

# Next target is market structure analysis

# Next target on Annie's side is portfolio management
# Step 1: Build out portfolio api and controllers.
# Step 2: Here first! Build an asset correlation calculator
print(os.path.abspath(get_output_path("CLS", "1m")))

def get_data_from(tickers:list, annie=False, tf="1m"):
    # 2 path function
    data_arr = []
    if not annie:
        logger.info("Path A")
        try:
            print(os.getcwd())
            asyncio.run(data.acquire_all(tickers))
        except Exception as e:
            logger.info(e)
        for tick in tickers:
            with open(f"data/{tf}/{tick}.json", "r") as file:
                json_data = json.load(file)
                data_arr.append(json_data)
        return data_arr
    logger.info("Path B")
    for tick in tickers:
        json_data = data_reqs.get_data(tick, tf)
        data_arr.append(json_data)
    return data_arr



# ionq = data_reqs.get_data("IONQ", "1d", 1000).data
# ntla = data_reqs.get_data("NTLA", "1d", 1000).data


def add_log_returns(df):
    if df is None or df.empty or "close" not in df.columns:
        return df
    df["log_returns"] = np.log(df["close"]) / np.log(df["close"]).shift(1)
    return df
def correlation(arr1, arr2):
    if len(arr1) != len(arr2):
        return "Cannot compare lists that are not the same size"

    arr1 = arr1 - arr1.mean()
    arr2 = arr2 - arr2.mean()

    arr3 = arr1 * arr2
    
    covarience = arr3.mean()
    coefficient = covarience/(arr1.std() * arr2.std())
    return coefficient
  

# add_log_returns(ntla)
# add_log_returns(ionq)
# a = ionq.set_index("timestamp")["log_returns"]
# b = ntla.set_index("timestamp")["log_returns"]

# aligned = pd.concat([a, b], axis=1, keys=["a", "b"], join="inner").dropna()

# arr1 = aligned["a"].to_numpy()
# arr2 = aligned["b"].to_numpy()


# # print(ionq_log, ntla_log)
# print(correlation(arr1, arr2))
import os
import sys
import logging
import json
import pandas as pd
import numpy as np
import asyncio
from pathlib import Path
from annie_reqs import data_reqs
from backtestingEnv.dataframes import EstablishDataframe
# from data_core import data, data_operators
# from data_core.data import get_output_path
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))


class Node:
    def __init__(self, value):
        self.value = value
        self.neighbors = {}

    def __repr__(self):
        return f"Node({self.value}, neighbors={self.neighbors})"
            
# Non-Directed graph with market correlations as edges
class CorrGraph:
    def __init__(self):
        self.vertices = {}

    def add_vertex(self, name):
        if name not in self.vertices:
            self.vertices[name] = Node(name)

    def add_edge(self, vertex1, vertex2) -> None:
        tick1 = self.vertices[vertex1].value
        tick2 = self.vertices[vertex2].value
        corr = None
        data_arr = get_data_from([tick1, tick2], tf="1d")
        
        df1 = EstablishDataframe(data_arr[tick1]).data
        df2 = EstablishDataframe(data_arr[tick2]).data
        # if not df1 or not df2:
        #     self.vertices[vertex1].neighbors[vertex2] = corr
        #     self.vertices[vertex2].neighbors[vertex1] = corr
        #     return
        if df1.empty or df2.empty:
            logger.warning("Skipping %s-%s: no data", tick1, tick2)
            return
        df1 = self.add_log_returns(df1)
        df2 = self.add_log_returns(df2)


        a = df1.set_index("timestamp")["log_returns"]
        b = df2.set_index("timestamp")["log_returns"]


        aligned = pd.concat([a, b], axis=1, keys=["a", "b"], join="inner").dropna()

        arr1 = aligned["a"].to_numpy()
        arr2 = aligned["b"].to_numpy()
        try:
            corr = self.correlation(arr1, arr2)
        except Exception as e:
            logger.info(e, vertex1, vertex2)
            return
        self.vertices[vertex1].neighbors[vertex2] = corr
        self.vertices[vertex2].neighbors[vertex1] = corr
        return

    def add_log_returns(self, df):
        if df is None or df.empty or "close" not in df.columns:
            return df
        df["log_returns"] = np.log(df["close"]) / np.log(df["close"]).shift(1)
        return df
    
    def correlation(self, arr1, arr2):
        if len(arr1) != len(arr2):
            return "Cannot compare lists that are not the same size"

        arr1 = arr1 - arr1.mean()
        arr2 = arr2 - arr2.mean()
        if len(arr1) < 30:
            raise ValueError(f"only {len(arr1)} overlapping observations")
        if len(arr2) < 30:
            raise ValueError(f"only {len(arr1)} overlapping observations")
        arr3 = arr1 * arr2
        
        covarience = arr3.mean()
        coefficient = covarience/(arr1.std() * arr2.std())
        return coefficient

    def __repr__(self):
        lines = [f"{name}: {node.neighbors}" for name, node in self.vertices.items()]
        return "CorrGraph(\n  " + "\n  ".join(lines) + "\n)"


def build_graph(graph, lst):

    for n in lst:
        graph.add_vertex(n)
    names = list(graph.vertices)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            graph.add_edge(names[i], names[j])

    print(graph.__repr__())

def normalize_candles(rows, tf):
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    if "timestamp" not in df.columns:                      # daily JSON files use "date"
        df["timestamp"] = pd.to_datetime(df["date"]).astype("int64") // 10**9
    cols = ["timestamp", "open", "high", "low", "close", "volume"]
    return df[cols].sort_values("timestamp").reset_index(drop=True)

def get_data_from(tickers:list, tf="1m"):
    data_dict = {tick: data_reqs.get_data(tick, tf) for tick in tickers}
    return data_dict
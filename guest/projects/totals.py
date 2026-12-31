"""Summarize example electricity readings using only standard Python."""
import csv
from pathlib import Path

with Path(__file__).with_name("readings.csv").open() as stream:
    rows = list(csv.DictReader(stream))

solar = sum(int(row["solar_wh"]) for row in rows)
load = sum(int(row["load_wh"]) for row in rows)
print(f"Generation   {solar:>6,} Wh")
print(f"Demand       {load:>6,} Wh")
print(f"Net energy   {solar - load:>+6,} Wh")

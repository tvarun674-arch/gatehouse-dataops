import os, json, sqlite3, zipfile
from pathlib import Path
import pandas as pd
import numpy as np

root = Path(os.getenv("DATA_DIR", "."))
db = sqlite3.connect("work.sqlite")


def save(df, name):
    df.to_sql(name, db, index=False, if_exists="replace", chunksize=5000)


def sql(query):
    return pd.read_sql_query(query, db)


def publish(frame):
    assert len(frame) and not frame.isna().any().any()
    save(frame, "report")
    Path("report.tmp").write_text(frame.to_json(orient="records", double_precision=3))
    Path("report.tmp").replace("report.json")
    print(frame.shape, frame.head(2))


def load(table):
    with zipfile.ZipFile(root / "orders.zip") as z:
        return pd.read_csv(z.open("olist_" + table + "_dataset.csv"))


items = load("order_items")
runs = []
for scenario in [
    "Baseline",
    "Duplicate key",
    "Missing price",
    "Negative freight",
    "Schema drift",
    "Volume drop",
]:
    frame = items.copy()
    if scenario == "Duplicate key":
        frame = pd.concat([frame, frame.head(30)])
    if scenario == "Missing price":
        frame.loc[:249, "price"] = np.nan
    if scenario == "Negative freight":
        frame.loc[:11, "freight_value"] = -1
    if scenario == "Schema drift":
        frame = frame.drop(columns="seller_id")
    if scenario == "Volume drop":
        frame = frame.head(80000)
    checks = {
        "Schema": len(set(items) - set(frame)),
        "Unique lines": frame.duplicated(["order_id", "order_item_id"]).sum(),
        "Required prices": frame.price.isna().sum(),
        "Freight range": frame.freight_value.lt(0).sum(),
        "Volume floor": max(0, int(len(items) * 0.95) - len(frame)),
    }
    for rule, count in checks.items():
        runs.append([scenario, rule, count, len(frame)])
save(pd.DataFrame(runs, columns=["scenario", "rule", "failures", "rows"]), "checks")
publish(
    sql(
        "select *,max(failures) over(partition by scenario)>0 blocked from checks order by rowid"
    )
)

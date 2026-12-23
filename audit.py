import json
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from main_db import HOME, ensure, fields

def prepare(home=HOME, **source):
    """Check the plaintext source database and choose the demo customers from it."""
    path,config = ensure(home,**source)
    with closing(sqlite3.connect(path)) as db:
        return select(db,config)

def select(db, config):
    report = {}
    def rows(table, keys):
        file = config[table]["file"]
        # Tables that share one file are reported separately.
        stats = report[file if file not in report else f"{file} ({table})"] = Counter()
        seen = set()
        for row in db.execute(f"SELECT {fields(config,table)} FROM {table} ORDER BY rowid"):
            stats["rows"] += 1
            if any(not (v or "").strip() for v in row):
                stats["missing"] += 1
                continue
            key = row[:keys]
            if key in seen:
                raise ValueError(f"{file} duplicate key")
            seen.add(key)
            yield [v.strip() for v in row]
    owners = dict(rows("users",1))
    orders = {}
    groups = defaultdict(list)
    counts = report["checks"] = Counter()
    counts["unique_customers"] = len(set(owners.values()))
    counts["repeat_unique_ids_extra_rows"] = len(owners)-counts["unique_customers"]
    used = set()
    for oid, cid, status, date in rows("orders",1):
        if cid not in owners:
            counts["unknown_customer"] += 1
            continue
        try:
            datetime.strptime(date,"%Y-%m-%d %H:%M:%S")
        except ValueError:
            counts["bad_date"] += 1
            continue
        used.add(cid)
        orders[oid] = dict(id=oid,date=date,status=status,lines=[])
        groups[owners[cid]].append(orders[oid])
    counts["unused_customers"] = len(owners)-len(used)
    for oid, seq, method, installments, value in rows("payments",2):
        if oid not in orders:
            counts["unknown_order"] += 1
            continue
        if not (re.fullmatch(r"[1-9][0-9]*",seq) and re.fullmatch("[0-9]+",installments)
                and re.fullmatch(r"[0-9]+[.][0-9]{2}",value)):
            counts["invalid_payment"] += 1
            continue
        counts["method_"+method] += 1
        counts["zero_installments"] += int(installments=="0")
        counts["zero_value"] += int(value=="0.00")
        orders[oid]["lines"].append(dict(seq=int(seq),method=method,count=int(installments),brl=value))
    for order in orders.values():
        order["lines"].sort(key=lambda x:x["seq"])
    counts["orders"] = len(orders)
    counts["without_payment"] = sum(not o["lines"] for o in orders.values())
    counts["multiple_payments"] = sum(len(o["lines"])>1 for o in orders.values())
    candidates = sorted((uid for uid,g in groups.items() if len(g)>1 and all(o["lines"] for o in g)),
                        key=lambda uid:(-max(len(o["lines"]) for o in groups[uid]),uid))
    # Keep the original two accounts stable and add varied order histories.
    selected = candidates[:2]
    for count in (3, 4, 5, 6):
        selected.extend([uid for uid in candidates[2:] if len(groups[uid]) == count][:1])
    remaining = sorted(set(candidates) - set(selected),
                       key=lambda uid: (-len({o["status"] for o in groups[uid]}),
                                        -len(groups[uid]), uid))
    selected.extend(remaining[:100-len(selected)])
    # A smaller dataset gives fewer demo accounts.
    if not selected:
        raise ValueError("Birden çok ödemeli siparişi olan müşteri bulunamadı.")
    demo = {uid:sorted(groups[uid],key=lambda o:o["date"],reverse=True) for uid in selected}
    report["demo_orders_payments"] = [(len(g),sum(len(o["lines"]) for o in g)) for g in demo.values()]
    print(json.dumps(report,indent=2))
    return demo

if __name__ == "__main__":
    prepare()

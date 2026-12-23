import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def prepare(root=ROOT/"raw"):
    report = {}
    def rows(table, fields, keys):
        file = f"olist_{table}_dataset.csv"
        stats = report[file] = Counter()
        seen = set()
        with (root/file).open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not set(fields) <= set(reader.fieldnames):
                raise ValueError(file)
            for row in reader:
                stats["rows"] += 1
                if any(not (row[k] or "").strip() for k in fields):
                    stats["missing"] += 1
                    continue
                key = tuple(row[k] for k in keys)
                if key in seen:
                    raise ValueError(f"{file} duplicate key")
                seen.add(key)
                yield [row[k].strip() for k in fields]
    owners = dict(rows("customers", ["customer_id","customer_unique_id"], ["customer_id"]))
    orders = {}
    groups = defaultdict(list)
    counts = report["checks"] = Counter()
    counts["unique_customers"] = len(set(owners.values()))
    counts["repeat_unique_ids_extra_rows"] = len(owners)-counts["unique_customers"]
    used = set()
    for oid, cid, status, date in rows("orders",["order_id","customer_id","order_status","order_purchase_timestamp"],["order_id"]):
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
    for oid, seq, method, installments, value in rows("order_payments",
            ["order_id","payment_sequential","payment_type","payment_installments","payment_value"],
            ["order_id","payment_sequential"]):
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
        selected.append(next(uid for uid in candidates[2:] if len(groups[uid]) == count))
    remaining = sorted(set(candidates) - set(selected),
                       key=lambda uid: (-len({o["status"] for o in groups[uid]}),
                                        -len(groups[uid]), uid))
    selected.extend(remaining[:100-len(selected)])
    if len(selected) != 100:
        raise ValueError("100 uygun müşteri bulunamadı.")
    demo = {uid:sorted(groups[uid],key=lambda o:o["date"],reverse=True) for uid in selected}
    report["demo_orders_payments"] = [(len(g),sum(len(o["lines"]) for o in g)) for g in demo.values()]
    print(json.dumps(report,indent=2))
    return demo

if __name__ == "__main__":
    prepare()

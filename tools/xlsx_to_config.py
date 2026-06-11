#!/usr/bin/env python3
"""Zet het Sankey-invulblad (xlsx) om naar een config.json.

Gebruik:  python xlsx_to_config.py invulblad.xlsx <project-id> "<Naam>" [uitvoer.json]
Vereist:  pip install openpyxl
"""
import json, sys
from openpyxl import load_workbook

if len(sys.argv) < 4:
    sys.exit("Gebruik: python xlsx_to_config.py invulblad.xlsx <project-id> \"<Naam>\" [uit.json]")

XLSX, PID, NAAM = sys.argv[1], sys.argv[2], sys.argv[3]
OUT = sys.argv[4] if len(sys.argv) > 4 else f"{PID}-config.json"

wb = load_workbook(XLSX, data_only=True)

def rows(name):
    ws = wb[name]
    hdr = [c.value for c in ws[1]]
    out = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if all(v is None for v in r):
            continue
        out.append(dict(zip(hdr, r)))
    return out

def truthy(v):
    return str(v).strip().upper() in ("TRUE", "1", "X", "JA", "YES")

def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0

cfg = {"project": PID, "naam": NAAM, "layout": {"gap": 42}, "meters": {}, "valves": {}, "diagrams": {}}

for m in rows("Meters"):
    if not m.get("id"):
        continue
    cfg["meters"][str(m["id"]).strip()] = {
        "naam": m.get("naam") or "",
        "kW": m.get("kW_param (DataMiner)") or "",
        "kWh": m.get("kWh_param (DataMiner)") or "",
    }

for v in rows("Valves"):
    if not v.get("id"):
        continue
    vals = str(v.get("values") or "").split(",")
    cfg["valves"][str(v["id"]).strip()] = {
        "naam": v.get("naam") or "",
        "state": v.get("state_param (DataMiner)") or "",
        "values": [x.strip() for x in vals if x.strip()],
    }

def diagram(dom):
    return cfg["diagrams"].setdefault(dom, {"label": dom.upper(), "nodes": [], "flows": []})

for n in rows("Nodes"):
    if not n.get("id"):
        continue
    dom = str(n.get("diagram") or "hvac").strip()
    node = {"id": str(n["id"]).strip(), "naam": n.get("naam") or "",
            "type": n.get("type") or "", "x": num(n.get("x")), "y": num(n.get("y"))}
    if n.get("group"):
        node["group"] = str(n["group"]).strip()
    if truthy(n.get("showLoss")):
        node["showLoss"] = True
    if truthy(n.get("koel")):
        node["koel"] = True
    diagram(dom)["nodes"].append(node)

for f in rows("Flows"):
    if not f.get("id"):
        continue
    dom = str(f.get("diagram") or "hvac").strip()
    formule = f.get("formule")
    meter = f.get("meter")
    src = {"formula": str(formule).strip()} if formule else {"meter": str(meter).strip()}
    diagram(dom)["flows"].append({
        "id": str(f["id"]).strip(), "from": str(f["from"]).strip(), "to": str(f["to"]).strip(),
        "type": f.get("type") or "warm", "src": src,
    })

# validatie: flow-referenties moeten bestaande nodes zijn
errs = []
for dom, dia in cfg["diagrams"].items():
    ids = {n["id"] for n in dia["nodes"]}
    for fl in dia["flows"]:
        for side in ("from", "to"):
            if fl[side] not in ids:
                errs.append(f"[{dom}] flow {fl['id']}: onbekende node '{fl[side]}'")

json.dump(cfg, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("geschreven:", OUT)
for dom, dia in cfg["diagrams"].items():
    print(f"  {dom}: {len(dia['nodes'])} nodes, {len(dia['flows'])} flows")
if errs:
    print("LET OP - referentiefouten:")
    for e in errs:
        print("  -", e)
else:
    print("validatie OK - alle flow-referenties bestaan")

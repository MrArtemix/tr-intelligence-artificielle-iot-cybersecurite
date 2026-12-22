"""Garde-fou automatique : PYTHONPATH=. python check.py

Reprend le contrôle du kit (docs/00_Garde_fou.md), avec trois vérifications de plus :
chaque partition contient les deux classes, les gabarits SMS ne franchissent pas les
partitions, et les rapports ne contiennent plus de mention « À VÉRIFIER ».
"""
import pathlib, sys, pandas as pd
ok = True
def test(cond, msg):
    global ok; ok &= bool(cond); print("OK    " if cond else "ECHEC ", msg)
p = pathlib.Path("data/partitions.csv")
test(p.exists(), "partitions créées")
if p.exists():
    d = pd.read_csv(p)
    test(not d.duplicated(["capture", "uid"]).any(), "aucun flux dans deux partitions")
    g = d.groupby("split").capture.apply(set)
    dev = set().union(*[g.get(s, set()) for s in ("train", "val", "test_tr2", "test_tr4")])
    test(not dev & (g.get("env", set()) | g.get("unknown", set())), "captures inédite/inconnue hors développement")
e = pathlib.Path("data/effectifs_partitions.csv")
if e.exists():
    n = pd.read_csv(e).set_index("split")
    test((n[["0", "1"]] > 0).all().all(), "deux classes dans chaque partition IoT-23")
s = pathlib.Path("data/sms.csv.gz")
if s.exists():
    m = pd.read_csv(s)
    test(m.groupby("campagne").split.nunique().max() == 1, "aucun gabarit SMS dans deux partitions")
for f in ["TR2_qualite/results/test_tr2.csv", "TR3_robustesse/results/environnements.csv",
          "TR4_ids/results/test_final.csv", "TR5_spam/results/test.csv"]:
    test(pathlib.Path(f).exists(), f)
reports = sorted(pathlib.Path(".").glob("TR*/rapport_*.md"))
test(len(reports) == 5, f"5 rapports présents ({len(reports)})")
for r in reports:
    t = r.read_text(encoding="utf-8")
    n = t.count("À COMPLÉTER") + t.count("À VÉRIFIER")
    test(n == 0, f"{r} : {n} emplacement(s) à compléter ou à vérifier")
sys.exit(0 if ok else 1)

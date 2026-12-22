"""TR3. Ventilation des résultats déjà mesurés, par capture et par type d'attaque.

Le modèle est reconstruit à l'identique à partir de results/config_figee.json (même graine, même train) ;
aucun paramètre n'est changé. Le script vérifie que les totaux reproduisent environnements.csv.
Sorties : results/ventilation.csv, results/composition_plis.csv
Lancement (depuis la racine) : PYTHONPATH=. python TR3_robustesse/03_ventilation.py
"""
import json, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from src import ml
from src.common import load_split
from src.data import NUM, CAT
from src.utils import load_config, out_dir


def main():
    seed, D = load_config()["seed"], out_dir("TR3_robustesse")
    cfg = json.loads((D / "config_figee.json").read_text())
    tr = load_split("train")
    m = ml.make_model(RandomForestClassifier(n_estimators=100, max_depth=cfg["max_depth"], min_samples_leaf=cfg["min_leaf"],
                      class_weight="balanced", random_state=seed, n_jobs=-1), NUM, CAT).fit(tr[NUM + CAT], tr.y)
    ref = pd.read_csv(D / "environnements.csv").set_index("environnement")
    rows = []
    for nom, split in [("initial", "val"), ("inedit", "env"), ("inconnu", "unknown")]:
        e = load_split(split)
        e["pred"] = (m.predict_proba(e[NUM + CAT])[:, 1] >= cfg["seuil"]).astype(int)
        assert int(((e.pred == 1) & (e.y == 1)).sum()) == ref.loc[nom, "tp"], "modèle non reproduit"
        assert int(((e.pred == 1) & (e.y == 0)).sum()) == ref.loc[nom, "fp"], "modèle non reproduit"
        e["type"] = np.where(e.y == 1, e["detailed-label"].fillna("(non précisé)"), "Benin")
        for (cap, typ), g in e.groupby(["capture", "type"]):
            rows.append({"environnement": nom, "capture": cap, "type": typ, "flux": len(g),
                         "predits_malveillants": int(g.pred.sum()), "part_predite_malveillante": g.pred.mean()})
    pd.DataFrame(rows).to_csv(D / "ventilation.csv", index=False)
    plis = pd.read_csv(D / "index_plis.csv")
    plis = plis[plis.protocole == "groupe"].merge(tr[["capture", "uid", "y"]], on=["capture", "uid"])
    plis.groupby(["pli", "capture"]).y.agg(flux="size", malveillants="sum").reset_index().to_csv(
        D / "composition_plis.csv", index=False)


if __name__ == "__main__":
    main()

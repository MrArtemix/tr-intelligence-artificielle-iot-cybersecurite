import json, time, joblib, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from src import ml
from src.common import load_split, scores, binary_metrics
from src.data import NUM, CAT
from src.utils import load_config, out_dir

GRID = {"DT": [{"max_depth": d, "min_samples_leaf": l} for d in (8, 16) for l in (1, 10)],
        "RF": [{"max_depth": d, "n_estimators": n} for d in (12, None) for n in (100, 200)],
        "SVM": [{"C": c, "gamma": "scale"} for c in (1, 10)]}

def estimator(nom, params, seed):
    if nom == "DT": return DecisionTreeClassifier(class_weight="balanced", random_state=seed, **params)
    if nom == "RF": return RandomForestClassifier(class_weight="balanced", random_state=seed, n_jobs=-1, **params)
    return SVC(kernel="rbf", class_weight="balanced", cache_size=1000, **params)

def multiclass_labels(tr, other, min_n=50):
    lab = lambda d: d["detailed-label"].fillna(d["label"]).astype(str).where(d.y == 1, "Benin")
    a, b = lab(tr), lab(other)
    keep = set(a.value_counts()[lambda s: s >= min_n].index) | {"Benin"}
    return a.where(a.isin(keep), "Autre_malveillant"), b.where(b.isin(keep), "Autre_malveillant")

def main():
    seed, D = load_config()["seed"], out_dir("TR4_ids")
    tr, va = load_split("train"), load_split("val")
    sub = tr.sample(min(len(tr), 15000), random_state=seed)   # SVM RBF
    rows, best = [], {}
    for nom, grid in GRID.items():
        d = sub if nom == "SVM" else tr
        for params in grid:
            m = ml.make_model(estimator(nom, params, seed), NUM, CAT)
            t = time.perf_counter(); m.fit(d[NUM + CAT], d.y); fit_s = time.perf_counter() - t
            met = binary_metrics(va.y, m.predict(va[NUM + CAT]))
            rows.append({"modele": nom, "params": json.dumps(params), "n_train": len(d), "fit_s": fit_s, **met})
            if nom not in best or met["f1_macro"] > best[nom][0]:
                best[nom] = (met["f1_macro"], params, m)
    pd.DataFrame(rows).to_csv(D / "comparaison_binaire_val.csv", index=False)
    nom = max(best, key=lambda k: best[k][0]); _, params, m = best[nom]
    p = scores(m, va[NUM + CAT]); thr = ml.best_threshold(va.y, p)
    thr = float(min(thr, np.max(p)))
    ytr, yva = multiclass_labels(tr, va)
    mc = []
    for k, (_, prm, _) in best.items():
        idx = sub.index if k == "SVM" else tr.index
        mm = ml.make_model(estimator(k, prm, seed), NUM, CAT).fit(tr.loc[idx, NUM + CAT], ytr.loc[idx])
        mc.append({"modele": k, "f1_macro": f1_score(yva, mm.predict(va[NUM + CAT]), average="macro", zero_division=0)})
        if k == nom: joblib.dump(mm, D / "modele_multiclasse.joblib")
    pd.DataFrame(mc).to_csv(D / "comparaison_multiclasse_val.csv", index=False)
    joblib.dump(m, D / "modele_binaire.joblib")
    (D / "best_params.json").write_text(json.dumps({"modele": nom, "params": params, "seuil": thr}))

if __name__ == "__main__":
    main()

import json, pickle, time, numpy as np, pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.pipeline import Pipeline
from src import ml
from src.common import load_split, binary_metrics, plt, savefig
from src.data import NUM, CAT
from src.utils import load_config, out_dir

def main():
    seed, D = load_config()["seed"], out_dir("TR2_qualite")
    final = D / "test_tr2.csv"
    if final.exists():
        raise SystemExit("Test TR2 déjà exécuté : ne pas recommencer.")
    tr, va, te = load_split("train"), load_split("val"), load_split("test_tr2")
    X = tr[NUM + CAT]
    def build(reducer):
        base = ml.make_model(RandomForestClassifier(n_estimators=100, class_weight="balanced",
                             random_state=seed, n_jobs=-1), NUM, CAT)
        if reducer is not None:
            base.steps.insert(1, ("reduce", reducer))
        return base
    rows, models = [], {}
    for nom, red in [("Toutes", None)] + [(f"PCA_{int(s*100)}", PCA(n_components=s, svd_solver="full"))
                                         for s in (0.80, 0.90, 0.95, 0.99)]:
        m = build(red); t = time.perf_counter(); m.fit(X, tr.y); fit_s = time.perf_counter() - t
        t = time.perf_counter(); p = m.predict(va[NUM + CAT]); pred_s = time.perf_counter() - t
        dims = m.named_steps["reduce"].n_components_ if red is not None else m.named_steps["clf"].n_features_in_
        rows.append({"variante": nom, "dimensions": int(dims), "fit_s": fit_s, "pred_s": pred_s,
                     "taille_Ko": len(pickle.dumps(m)) / 1024, **binary_metrics(va.y, p)})
        models[nom] = m
    res = pd.DataFrame(rows); res.to_csv(D / "comparaison_pca_val.csv", index=False)
    pre = build(None).named_steps["pre"]
    cum = np.cumsum(PCA(svd_solver="full").fit(pre.fit_transform(X)).explained_variance_ratio_)
    plt.plot(range(1, len(cum) + 1), cum, marker="o")
    for s in (.8, .9, .95, .99): plt.axhline(s, ls="--", lw=.7)
    plt.xlabel("Nombre de composantes"); plt.ylabel("Variance expliquée cumulée")
    savefig(D.parent / "figures" / "variance_cumulee.png")
    # Règle fixée d'avance : meilleur F1 macro en validation, puis le moins de dimensions
    best = res.sort_values(["f1_macro", "dimensions"], ascending=[False, True]).iloc[0]["variante"]
    p = models[best].predict(te[NUM + CAT])
    pd.DataFrame([{"variante": best, **binary_metrics(te.y, p)}]).to_csv(final, index=False)
    (D / "rapport_par_classe_test.txt").write_text(classification_report(te.y, p, zero_division=0))

if __name__ == "__main__":
    main()

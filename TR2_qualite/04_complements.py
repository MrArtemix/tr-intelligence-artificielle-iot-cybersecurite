"""TR2. Analyses complémentaires, menées APRÈS la lecture du test et sur la VALIDATION uniquement.

Elles n'ont servi à aucun choix : le test TR2 est figé. Elles expliquent deux constats :
1. l'ACP retient une seule composante quel que soit le seuil (effet de l'échelle) ;
2. les variantes à 10 variables égalent le modèle complet : quel gain de ressources ?
Sorties : results/pca_complement_val.csv, results/ressources_selection_val.csv, figures/variance_cumulee_comparee.png
Lancement (depuis la racine) : PYTHONPATH=. python TR2_qualite/04_complements.py
"""
import json, pickle, time, numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from src import ml
from src.common import load_split, binary_metrics, plt, savefig
from src.data import NUM, CAT
from src.utils import load_config, out_dir


def pre_log_standard():
    """Variante : log(1+x) puis StandardScaler sur les numériques (port exclu du log)."""
    return ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True),
                              FunctionTransformer(np.log1p, feature_names_out="one-to-one"), StandardScaler()), NUM),
        ("cat", make_pipeline(SimpleImputer(strategy="constant", fill_value="absent", keep_empty_features=True),
                              OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=10)), CAT)],
        sparse_threshold=0)


def main():
    seed, D = load_config()["seed"], out_dir("TR2_qualite")
    tr, va = load_split("train"), load_split("val")
    X, V = tr[NUM + CAT], va[NUM + CAT]
    rf = lambda: RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=seed, n_jobs=-1)

    # 1. Variance cumulée : prétraitement du protocole (RobustScaler) contre log1p + StandardScaler
    courbes, rows = {}, []
    for nom, pre in [("Robust (protocole)", ml.make_model(None, NUM, CAT).named_steps["pre"]),
                     ("log1p + Standard", pre_log_standard())]:
        A = pre.fit_transform(X)
        courbes[nom] = np.cumsum(PCA(svd_solver="full").fit(A).explained_variance_ratio_)
        for s in (0.80, 0.90, 0.95, 0.99):
            m = Pipeline([("pre", pre), ("reduce", PCA(n_components=s, svd_solver="full")), ("clf", rf())])
            t = time.perf_counter(); m.fit(X, tr.y); fit_s = time.perf_counter() - t
            rows.append({"pretraitement": nom, "seuil_variance": s, "dimensions": int(m.named_steps["reduce"].n_components_),
                         "fit_s": fit_s, **binary_metrics(va.y, m.predict(V))})
    pd.DataFrame(rows).to_csv(D / "pca_complement_val.csv", index=False)
    plt.figure(figsize=(7, 4))
    for nom, c in courbes.items():
        plt.plot(range(1, len(c) + 1), c, marker=".", label=nom)
    for s in (.8, .9, .95, .99):
        plt.axhline(s, ls="--", lw=.6, color="grey")
    plt.xlabel("Nombre de composantes"); plt.ylabel("Variance expliquée cumulée"); plt.legend()
    savefig(D.parent / "figures" / "variance_cumulee_comparee.png")

    # 2. Ressources des variantes de sélection (mêmes 10 variables que variables_retenues.json)
    pre = ml.make_model(None, NUM, CAT).named_steps["pre"]
    A, B = pre.fit_transform(X), pre.transform(V)
    names = list(pre.get_feature_names_out())
    sel = json.loads((D / "variables_retenues.json").read_text())
    res = []
    for nom, cols in sel.items():
        idx = [names.index(c) for c in cols]
        clf = rf().fit(A[:, idx], tr.y)
        t = time.perf_counter(); p = clf.predict(B[:, idx]); pred_s = time.perf_counter() - t
        res.append({"variante": nom, "dimensions": len(idx), "pred_s_validation": pred_s,
                    "taille_Ko": len(pickle.dumps(clf)) / 1024, "noeuds_total": int(sum(e.tree_.node_count for e in clf.estimators_)),
                    "f1_macro": binary_metrics(va.y, p)["f1_macro"]})
    pd.DataFrame(res).to_csv(D / "ressources_selection_val.csv", index=False)


if __name__ == "__main__":
    main()

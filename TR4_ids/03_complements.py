"""TR4. Compléments menés APRÈS le test final, sur la VALIDATION uniquement. Ils n'ont modifié aucun choix.

1. Latence unitaire de la forêt retenue avec n_jobs=1 : le test a mesuré environ 44 ms par flux avec n_jobs=-1 ;
   on vérifie la part due au lancement des fils d'exécution.
2. Diagnostic de l'échec du SVM RBF : même grille, mêmes 15 000 flux, mais log(1+x) puis StandardScaler.
Sorties : results/latence_complement_val.csv, results/svm_diagnostic_val.csv
Lancement (depuis la racine) : PYTHONPATH=. python TR4_ids/03_complements.py
"""
import time, joblib, numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from src.common import load_split, scores, binary_metrics
from src.data import NUM, CAT
from src.utils import load_config, out_dir


def main():
    seed, D = load_config()["seed"], out_dir("TR4_ids")
    tr, va = load_split("train"), load_split("val")
    F = NUM + CAT
    m = joblib.load(D / "modele_binaire.joblib")
    rows = []
    for nj in (-1, 1):
        m.named_steps["clf"].set_params(n_jobs=nj)
        lat = []
        for i in range(500):
            t = time.perf_counter(); scores(m, va[F].iloc[[i]]); lat.append((time.perf_counter() - t) * 1000)
        t = time.perf_counter(); scores(m, va[F]); batch = time.perf_counter() - t
        rows.append({"n_jobs": nj, "latence_p50_ms": np.percentile(lat, 50), "latence_p95_ms": np.percentile(lat, 95),
                     "debit_lot_flux_s": len(va) / batch})
    pd.DataFrame(rows).to_csv(D / "latence_complement_val.csv", index=False)

    pre = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True),
                              FunctionTransformer(np.log1p), StandardScaler()), NUM),
        ("cat", make_pipeline(SimpleImputer(strategy="constant", fill_value="absent", keep_empty_features=True),
                              OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=10)), CAT)],
        sparse_threshold=0)
    sub = tr.sample(min(len(tr), 15000), random_state=seed)
    res = []
    for c in (1, 10):
        s = Pipeline([("pre", pre), ("clf", SVC(kernel="rbf", C=c, gamma="scale", class_weight="balanced", cache_size=1000))])
        t = time.perf_counter(); s.fit(sub[F], sub.y); fit_s = time.perf_counter() - t
        res.append({"pretraitement": "log1p + StandardScaler", "C": c, "n_train": len(sub), "fit_s": fit_s,
                    **binary_metrics(va.y, s.predict(va[F]))})
    pd.DataFrame(res).to_csv(D / "svm_diagnostic_val.csv", index=False)


if __name__ == "__main__":
    main()

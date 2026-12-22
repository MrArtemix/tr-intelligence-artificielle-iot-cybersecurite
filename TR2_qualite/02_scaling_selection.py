import json, time, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import RFE, mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import MinMaxScaler, StandardScaler, RobustScaler
from src import ml
from src.common import load_split, binary_metrics
from src.data import NUM, CAT
from src.utils import load_config, out_dir

def main():
    seed, D = load_config()["seed"], out_dir("TR2_qualite")
    tr, va = load_split("train"), load_split("val")
    X, V = tr[NUM + CAT], va[NUM + CAT]
    rows = []
    for nom, sc in [("MinMax", MinMaxScaler()), ("Standard", StandardScaler()), ("Robust", RobustScaler())]:
        m = ml.make_model(LogisticRegression(max_iter=2000, class_weight="balanced"), NUM, CAT, sc)
        t = time.perf_counter(); m.fit(X, tr.y); dt = time.perf_counter() - t
        rows.append({"scaler": nom, "fit_s": dt, **binary_metrics(va.y, m.predict(V))})
    pd.DataFrame(rows).to_csv(D / "comparaison_scalers.csv", index=False)

    pre = ml.make_model(None, NUM, CAT).named_steps["pre"]
    A, B = pre.fit_transform(X), pre.transform(V)
    names = pre.get_feature_names_out()
    k = min(10, A.shape[1])
    mi = mutual_info_classif(A, tr.y, random_state=seed)
    rfe = RFE(LogisticRegression(max_iter=2000, class_weight="balanced"), n_features_to_select=k).fit(A, tr.y)
    rf = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=seed, n_jobs=-1).fit(A, tr.y)
    sel = {"Filter_MI": np.argsort(mi)[::-1][:k], "Wrapper_RFE": np.where(rfe.support_)[0],
           "Embedded_RF": np.argsort(rf.feature_importances_)[::-1][:k], "Toutes": np.arange(A.shape[1])}
    pd.DataFrame({"variable": names, "MI": mi, "RFE_rang": rfe.ranking_,
                  "RF_importance": rf.feature_importances_}).to_csv(D / "scores_selection.csv", index=False)
    rows = []
    for nom, idx in sel.items():
        clf = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=seed, n_jobs=-1)
        t = time.perf_counter(); clf.fit(A[:, idx], tr.y); dt = time.perf_counter() - t
        rows.append({"variante": nom, "dimensions": len(idx), "fit_s": dt,
                     **binary_metrics(va.y, clf.predict(B[:, idx]))})
    pd.DataFrame(rows).to_csv(D / "comparaison_selection.csv", index=False)
    (D / "variables_retenues.json").write_text(json.dumps({n: [str(names[i]) for i in v] for n, v in sel.items()}, indent=2))

if __name__ == "__main__":
    main()

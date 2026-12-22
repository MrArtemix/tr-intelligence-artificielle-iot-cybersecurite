import json, time, joblib, numpy as np, pandas as pd
from sklearn.base import clone
from sklearn.metrics import classification_report, ConfusionMatrixDisplay
from src import ml
from src.common import load_split, scores, binary_metrics, plt, savefig
from src.data import NUM, CAT
from src.utils import load_config, out_dir, dump_env

def main():
    import importlib.util, pathlib
    seed, D = load_config()["seed"], out_dir("TR4_ids")
    if (D / "test_final.csv").exists():
        raise SystemExit("Test final déjà exécuté : ne pas recommencer.")
    dump_env("TR4_ids")
    spec = importlib.util.spec_from_file_location("c", pathlib.Path(__file__).with_name("01_compare.py"))
    cmp_ = importlib.util.module_from_spec(spec); spec.loader.exec_module(cmp_)
    best = json.loads((D / "best_params.json").read_text()); thr = best["seuil"]
    m, mm = joblib.load(D / "modele_binaire.joblib"), joblib.load(D / "modele_multiclasse.joblib")
    tr, va, te, unk = load_split("train"), load_split("val"), load_split("test_tr4"), load_split("unknown")
    F = NUM + CAT
    fig = D.parent / "figures"
    pred = (scores(m, te[F]) >= thr).astype(int)
    ConfusionMatrixDisplay.from_predictions(te.y, pred); savefig(fig / "confusion_binaire.png")
    _, yte = cmp_.multiclass_labels(tr, te); pm = mm.predict(te[F])
    ConfusionMatrixDisplay.from_predictions(yte, pm, xticks_rotation=90); savefig(fig / "confusion_multiclasse.png")
    (D / "rapport_multiclasse_test.txt").write_text(classification_report(yte, pm, zero_division=0))
    lat = []
    for i in range(min(500, len(te))):
        t = time.perf_counter(); scores(m, te[F].iloc[[i]]); lat.append((time.perf_counter() - t) * 1000)
    t = time.perf_counter(); scores(m, te[F]); batch = time.perf_counter() - t
    pd.DataFrame([{**binary_metrics(te.y, pred), "latence_p50_ms": np.percentile(lat, 50),
        "latence_p95_ms": np.percentile(lat, 95), "debit_lot_flux_s": len(te) / batch,
        "taille_Ko": (D / "modele_binaire.joblib").stat().st_size / 1024,
        "rappel_famille_inconnue": float((scores(m, unk.loc[unk.y == 1, F]) >= thr).mean())}]).to_csv(D / "test_final.csv", index=False)
    imp = ml.perm_importance(m, va[F], va.y, seed)
    imp.to_csv(D / "importance_permutation_val.csv", index=False)
    top = imp.head(10)[::-1]; plt.barh(top.feature, top["mean"], xerr=top["std"]); savefig(fig / "importance.png")
    rows = []   # ablation, sur validation uniquement
    for nom, drop in [("complet", []), ("sans_port", ["id.resp_p"]), ("sans_history_state", ["history", "conn_state"])]:
        num, cat = [c for c in NUM if c not in drop], [c for c in CAT if c not in drop]
        am = ml.make_model(clone(m.named_steps["clf"]), num, cat)
        d = tr.sample(min(len(tr), 15000), random_state=seed) if best["modele"] == "SVM" else tr
        am.fit(d[num + cat], d.y)
        rows.append({"variante": nom, **binary_metrics(va.y, am.predict(va[num + cat]))})
    pd.DataFrame(rows).to_csv(D / "ablation_val.csv", index=False)

if __name__ == "__main__":
    main()

"""02_train.py. Entraînement et sélection du meilleur modèle sur validation."""
import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

from src import tr5
from src.common import plt, savefig
from src.utils import ROOT, load_config, out_dir


def main():
    cfg = load_config()
    D = out_dir("TR5_spam")

    df = pd.read_csv(ROOT / "data" / "sms.csv.gz")
    tr = df[df.split == "train"]
    va = df[df.split == "val"]

    c_fp = cfg["tr5"]["cost_fp"]
    c_fn = cfg["tr5"]["cost_fn"]

    est = {
        "NB":  lambda: MultinomialNB(),
        "LR":  lambda: LogisticRegression(max_iter=2000, random_state=cfg["seed"]),
        "SVM": lambda: CalibratedClassifierCV(LinearSVC(random_state=cfg["seed"], max_iter=5000), cv=3),
    }

    rows = []
    best = None  # (cout, model, seuil, scores_val, nom)

    for kind in ("bow", "tfidf"):
        for ngram in ((1, 1), (1, 2)):
            for nom, make_est in est.items():
                m = tr5.text_model(make_est(), kind, ngram).fit(tr.text, tr.y)
                p = m.predict_proba(va.text)[:, 1]
                thr = min(tr5.best_threshold_grid(va.y, p, c_fp, c_fn), 1.0)
                tn, fp, fn, tp = confusion_matrix(
                    va.y, (p >= thr).astype(int), labels=[0, 1]
                ).ravel()
                cost = c_fp * fp + c_fn * fn
                rows.append({
                    "representation": kind,
                    "ngram": str(ngram),
                    "modele": nom,
                    "seuil": round(thr, 4),
                    "cout": cost,
                    "fp": fp,
                    "fn": fn,
                    "f1_macro_0.5": round(f1_score(va.y, p >= .5, average="macro"), 4),
                    "vocabulaire": len(m[0].vocabulary_),
                })
                label = f"{nom} {kind} {ngram}"
                print(f"  {label:30s}  coût={cost:5d}  FP={fp:3d}  FN={fn:3d}  seuil={thr:.3f}")
                if best is None or cost < best[0]:
                    best = (cost, m, thr, p, label)

    pd.DataFrame(rows).to_csv(D / "comparaison_val.csv", index=False)

    # Courbe coût / seuil pour le meilleur modèle
    _, m, thr, p, nom = best
    grid = np.linspace(0, 1, 201)
    fig, ax = plt.subplots()
    for cfp in cfg["tr5"]["sensitivity_cost_fp"]:
        costs = [
            cfp * ((p >= t) & (va.y == 0)).sum()
            + c_fn * ((p < t) & (va.y == 1)).sum()
            for t in grid
        ]
        ax.plot(grid, costs, label=f"FP={cfp}")
    ax.axvline(thr, color="k", ls="--", label=f"seuil retenu={thr:.3f}")
    ax.set_yscale("symlog")
    ax.set_xlabel("Seuil")
    ax.set_ylabel("Coût (validation)")
    ax.set_title(f"Sensibilité au coût FP, {nom}")
    ax.legend(fontsize=8)
    savefig(ROOT / "TR5_spam" / "figures" / "cout_seuil.png")

    # Vocabulaire
    pd.Series(sorted(m[0].vocabulary_)).to_csv(
        D / "vocabulaire.csv", index=False, header=["terme"]
    )

    # Modèle sérialisé
    joblib.dump({"model": m, "seuil": thr, "nom": nom}, D / "modele.joblib")

    print(f"\nMeilleur modèle : {nom}  |  seuil={thr:.4f}  |  coût={best[0]}")
    print("02_train.py terminé.")


if __name__ == "__main__":
    main()

"""04_complements.py. Analyses complémentaires, sur la validation seulement.

Lancé après le test, il ne change aucun choix : il recharge le modèle figé
(results/modele.joblib) et ne lit jamais la partition de test.
  1. sensibilité du seuil au coût d'un faux positif ;
  2. contrôle de l'étanchéité des gabarits entre partitions ;
  3. termes les plus lourds du SVM linéaire (moyenne des trois plis de calibration) ;
  4. figure coût / seuil redessinée (figures/cout_seuil.png).
"""
import joblib
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src import tr5  # nécessaire au chargement du modèle
from src.utils import ROOT, load_config, out_dir


def main():
    cfg, D = load_config(), out_dir("TR5_spam")
    df = pd.read_csv(ROOT / "data" / "sms.csv.gz")
    va = df[df.split == "val"]
    b = joblib.load(D / "modele.joblib")
    p = b["model"].predict_proba(va.text)[:, 1]
    y = va.y.to_numpy()

    # 1. Sensibilité au coût
    rows = []
    for cfp in cfg["tr5"]["sensitivity_cost_fp"]:
        thr = tr5.best_threshold_grid(y, p, cfp, cfg["tr5"]["cost_fn"])
        pred = (p >= thr).astype(int)
        m = tr5.binary_metrics_tr5(y, pred)
        rows.append({"cout_fp": cfp, "seuil": thr, "fp": m["fp"], "fn": m["fn"],
                     "rappel": round(m["recall"], 4), "fpr": round(m["fpr"], 5),
                     "cout": cfp * m["fp"] + cfg["tr5"]["cost_fn"] * m["fn"]})
    pd.DataFrame(rows).to_csv(D / "sensibilite_cout_val.csv", index=False)

    # Figure coût / seuil (remplace celle de 02_train.py, dont l'échelle affichait des valeurs négatives)
    grid = np.linspace(0, 1, 201)
    fig, ax = plt.subplots(figsize=(6.4, 4))
    for cfp in cfg["tr5"]["sensitivity_cost_fp"]:
        cost = [cfp * ((p >= t) & (y == 0)).sum() + cfg["tr5"]["cost_fn"] * ((p < t) & (y == 1)).sum() for t in grid]
        ax.plot(grid, cost, lw=2 if cfp == cfg["tr5"]["cost_fp"] else 1.2, label=f"coût d'un FP = {cfp}")
    ax.axvline(b["seuil"], color="k", ls="--", lw=1, label=f"seuil retenu = {b['seuil']:.3f}".replace(".", ","))
    ax.set_yscale("log"); ax.set_ylim(5, None)
    ax.set_xlabel("Seuil de décision"); ax.set_ylabel("Coût en validation (échelle log)")
    ax.set_title("Coût selon le seuil, SVM TF-IDF (1,1), validation", fontsize=10)
    ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(ROOT / "TR5_spam" / "figures" / "cout_seuil.png", dpi=200); plt.close(fig)

    # 2. Étanchéité des gabarits
    df["campagne"] = df.text.map(tr5.campaign_key)
    n_split = df.groupby("campagne").split.nunique()
    pd.DataFrame([{"gabarits": len(n_split),
                   "gabarits_dans_plusieurs_partitions": int((n_split > 1).sum())}]
                 ).to_csv(D / "etancheite_gabarits.csv", index=False)

    # 3. Termes les plus lourds
    vec, cal = b["model"][0], b["model"][-1]
    coef = np.mean([c.estimator.coef_[0] for c in cal.calibrated_classifiers_], axis=0)
    terms = np.array(vec.get_feature_names_out())
    order = np.argsort(coef)
    top = pd.concat([
        pd.DataFrame({"sens": "spam", "terme": terms[order[::-1][:20]], "poids": coef[order[::-1][:20]]}),
        pd.DataFrame({"sens": "ham", "terme": terms[order[:20]], "poids": coef[order[:20]]}),
    ])
    top.round(4).to_csv(D / "termes_influents.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False))
    print(top.head(20).to_string(index=False))


if __name__ == "__main__":
    main()

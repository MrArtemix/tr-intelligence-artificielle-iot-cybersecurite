"""03_test.py. Évaluation finale (une seule exécution autorisée)."""
import re
import joblib
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay, classification_report

from src import tr5  # nécessaire pour que joblib recharge le pipeline
from src.common import savefig
from src.tr5 import binary_metrics_tr5 as binary_metrics
from src.utils import ROOT, out_dir, dump_env


def main():
    D = out_dir("TR5_spam")

    if (D / "test.csv").exists():
        raise SystemExit("Test TR5 déjà exécuté. Supprimez results/test.csv UNIQUEMENT si le run précédent a planté.")

    dump_env("TR5_spam")

    b = joblib.load(D / "modele.joblib")
    te = pd.read_csv(ROOT / "data" / "sms.csv.gz").query("split == 'test'").copy()

    te["score"] = b["model"].predict_proba(te.text)[:, 1]
    te["pred"] = (te.score >= b["seuil"]).astype(int)

    # Métriques de test
    metrics = binary_metrics(te.y, te.pred)
    pd.DataFrame([{
        "modele": b["nom"],
        "seuil": b["seuil"],
        **metrics,
    }]).to_csv(D / "test.csv", index=False)

    # Rapport textuel
    (D / "rapport_test.txt").write_text(
        classification_report(te.y, te.pred, target_names=["ham", "spam"], zero_division=0),
        encoding="utf-8"
    )

    # Matrice de confusion
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots()
    ConfusionMatrixDisplay.from_predictions(
        te.y, te.pred,
        display_labels=["ham", "spam"],
        ax=ax,
        colorbar=False,
    )
    ax.set_title(f"Matrice de confusion, test\n{b['nom']}, seuil={b['seuil']:.3f}")
    savefig(ROOT / "TR5_spam" / "figures" / "confusion_test.png")

    # Erreurs (anonymisées)
    err = te[te.y != te.pred].copy()
    err["type"] = err.y.map({0: "faux_positif", 1: "faux_negatif"})
    err["text"] = (
        err.text
        .str.replace(r"\S+@\S+", "[email]", regex=True)
        .str.replace(r"\d{5,}", "[numero]", regex=True)
    )
    err[["type", "score", "text"]].to_csv(D / "erreurs.csv", index=False)

    print(f"\nTest terminé.")
    print(f"Modèle  : {b['nom']}")
    print(f"Seuil   : {b['seuil']:.4f}")
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"Précision (spam): {metrics['precision']:.4f}")
    print(f"Rappel (spam)   : {metrics['recall']:.4f}")
    print(f"FPR     : {metrics['fpr']:.4f}")
    print(f"FP={metrics['fp']}  FN={metrics['fn']}")
    print("03_test.py terminé.")


if __name__ == "__main__":
    main()

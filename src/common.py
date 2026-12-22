"""Chargement des partitions, métriques binaires et sauvegarde des figures."""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import f1_score, recall_score, precision_score, confusion_matrix
from src.utils import ROOT

_CACHE = {}


def load_split(*splits):
    if "df" not in _CACHE:
        _CACHE["df"] = pd.read_csv(ROOT / "data" / "dataset.csv.gz", low_memory=False)
    df = _CACHE["df"]
    return df[df["split"].isin(splits)].reset_index(drop=True)


def scores(model, X):
    """Score continu : probabilité si disponible, sinon marge."""
    return model.predict_proba(X)[:, 1] if hasattr(model, "predict_proba") else model.decision_function(X)


def binary_metrics(y, pred):
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"n": int(len(y)), "positifs": int(tp + fn),
            "f1_macro": f1_score(y, pred, average="macro", zero_division=0),
            "rappel": recall_score(y, pred, zero_division=0),
            "precision": precision_score(y, pred, zero_division=0),
            "fpr": fp / (fp + tn) if fp + tn else np.nan,
            "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}


def savefig(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout(); plt.savefig(path, dpi=150); plt.close()

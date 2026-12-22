"""Fonctions spécifiques à TR5. filtre intelligent de pourriels."""
import re
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.pipeline import make_pipeline


def clean(text):
    text = text.lower()
    text = re.sub(r"(https?://\S+|www\.\S+)", " urltoken ", text)
    text = re.sub(r"\d{5,}", " longnumtoken ", text)
    text = re.sub(r"\d+", " numtoken ", text)
    text = re.sub(r"[£$€]", " moneytoken ", text)
    return text


def campaign_key(text):
    """Clé de quasi-doublon : même campagne = même gabarit (sert de groupe)."""
    return " ".join(re.sub(r"[^a-z ]", " ", clean(text)).split())


def text_model(estimator, kind="tfidf", ngram=(1, 2)):
    V = TfidfVectorizer if kind == "tfidf" else CountVectorizer
    return make_pipeline(V(preprocessor=clean, ngram_range=ngram, min_df=2), estimator)


# --- Fonctions utilisées lors de l'exécution TR5 du 22/12/2026 -------------------------
# Elles diffèrent de src/ml.py et src/common.py (seuil cherché sur une grille de 201 valeurs,
# métriques avec exactitude). Elles sont gardées telles quelles pour que TR5 reste reproductible.
import numpy as np
from sklearn.metrics import accuracy_score, f1_score


def best_threshold_grid(y_true, scores, cost_fp, cost_fn):
    """Seuil minimisant cost_fp*FP + cost_fn*FN, cherché sur la grille 0, 0.005, ..., 1."""
    y_true, scores = np.asarray(y_true), np.asarray(scores)
    best_thr, best_cost = 0.5, float("inf")
    for t in np.linspace(0, 1, 201):
        preds = (scores >= t).astype(int)
        cost = cost_fp * int(((preds == 1) & (y_true == 0)).sum()) + \
               cost_fn * int(((preds == 0) & (y_true == 1)).sum())
        if cost < best_cost:
            best_cost, best_thr = cost, float(t)
    return best_thr


def binary_metrics_tr5(y_true, y_pred):
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    tp = int(((y_pred == 1) & (y_true == 1)).sum()); fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum()); tn = int(((y_pred == 0) & (y_true == 0)).sum())
    return {"accuracy": float(accuracy_score(y_true, y_pred)),
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
            "f1_macro": f1_score(y_true, y_pred, average="macro", zero_division=0),
            "fpr": fp / (fp + tn) if fp + tn else 0.0,
            "tp": tp, "fp": fp, "fn": fn, "tn": tn}

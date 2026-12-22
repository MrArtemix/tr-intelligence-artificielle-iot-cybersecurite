"""Briques d'apprentissage communes : découpages, pipeline sans fuite, seuil, importance."""
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler
from sklearn.model_selection import GroupShuffleSplit, train_test_split


def group_split(df, seed, test_groups=None):
    """Découpe par capture. Liste explicite recommandée (peu de captures)."""
    if test_groups:
        te = df["capture"].isin(test_groups).to_numpy()
        return np.where(~te)[0], np.where(te)[0]
    gss = GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=seed)
    return next(gss.split(df, df["y"], df["capture"]))


def random_split(df, seed):
    return train_test_split(np.arange(len(df)), test_size=0.3, stratify=df["y"], random_state=seed)


def check_split(df, tr, te, by_group=True):
    assert not set(tr) & set(te), "lignes partagées"
    if by_group:
        assert not set(df.iloc[tr]["capture"]) & set(df.iloc[te]["capture"]), "capture partagée"
    for name, idx in (("train", tr), ("test", te)):
        print(name, len(idx), df.iloc[idx]["y"].value_counts().to_dict())
        assert df.iloc[idx]["y"].nunique() == 2, f"{name} : une seule classe"


def make_model(estimator, num, cat, scaler=None):
    """Tout le prétraitement est appris dans fit(), donc sur Train seulement."""
    pre = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True),
                              scaler or RobustScaler()), num),
        ("cat", make_pipeline(SimpleImputer(strategy="constant", fill_value="absent", keep_empty_features=True),
                              OneHotEncoder(handle_unknown="infrequent_if_exist",
                                            min_frequency=10)), cat)],
        sparse_threshold=0)
    return Pipeline([("pre", pre), ("clf", estimator)])


def best_threshold(y_val, p_val, cost_fp=1.0, cost_fn=1.0):
    """Seuil choisi sur la VALIDATION uniquement ; règle : positif si score >= seuil."""
    y_val, p_val = np.asarray(y_val), np.asarray(p_val)
    cand = np.r_[np.unique(p_val), np.inf]
    cost = [cost_fp * np.sum((p_val >= t) & (y_val == 0)) +
            cost_fn * np.sum((p_val < t) & (y_val == 1)) for t in cand]
    return float(cand[int(np.argmin(cost))])


def perm_importance(model, X_val, y_val, seed, n_repeats=5):
    r = permutation_importance(model, X_val, y_val, scoring="f1_macro",
                               n_repeats=n_repeats, random_state=seed, n_jobs=-1)
    return pd.DataFrame({"feature": X_val.columns, "mean": r.importances_mean,
                         "std": r.importances_std}).sort_values("mean", ascending=False)

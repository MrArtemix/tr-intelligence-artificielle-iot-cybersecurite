"""TR3. Comparaison CV aléatoire/groupée, évaluation sur environnements et dérive PSI.

Conforme au script fourni dans docs/TR3_guide.md (§5), avec un seul ajout local :
l'appel à dump_env("TR3_robustesse") afin de générer results/environment.json
référencé par la section 8 du rapport (protocole inchangé).
"""
import json
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import brier_score_loss, f1_score, precision_recall_curve
from sklearn.model_selection import StratifiedKFold, StratifiedGroupKFold
from src import ml
from src.common import load_split, binary_metrics, plt, savefig
from src.data import NUM, CAT
from src.utils import dump_env, load_config, out_dir


def psi(ref, new, bins=10):
    """Calcule le Population Stability Index entre une distribution de référence et une nouvelle."""
    edges = np.unique(np.nanquantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 2:
        return np.nan
    edges[0], edges[-1] = -np.inf, np.inf
    a = np.histogram(ref.dropna(), edges)[0] / max(ref.notna().sum(), 1)
    b = np.histogram(new.dropna(), edges)[0] / max(new.notna().sum(), 1)
    a, b = np.clip(a, 1e-4, None), np.clip(b, 1e-4, None)
    return float(np.sum((b - a) * np.log(b / a)))


def main():
    seed, D = load_config()["seed"], out_dir("TR3_robustesse")
    # Garde anti-relecture : ne pas réexécuter l'évaluation sur les jeux figés
    if (D / "environnements.csv").exists():
        raise SystemExit("Evaluation TR3 déjà faite : ne pas recommencer.")
    dump_env("TR3_robustesse")

    tr = load_split("train")
    X, y, g = tr[NUM + CAT], tr.y, tr.capture

    def model(depth, leaf):
        return ml.make_model(
            RandomForestClassifier(
                n_estimators=100,
                max_depth=depth,
                min_samples_leaf=leaf,
                class_weight="balanced",
                random_state=seed,
                n_jobs=-1,
            ),
            NUM,
            CAT,
        )

    # 1. Validation croisée aléatoire stratifiée vs groupée par capture sur train uniquement
    protos = {
        "aleatoire": list(StratifiedKFold(3, shuffle=True, random_state=seed).split(X, y)),
        "groupe": list(StratifiedGroupKFold(3, shuffle=True, random_state=seed).split(X, y, g)),
    }
    rows, folds = [], []
    for proto, splits in protos.items():
        for i, (a, b) in enumerate(splits):
            folds += [
                {"protocole": proto, "pli": i, "capture": tr.capture.iat[j], "uid": tr.uid.iat[j]}
                for j in b
            ]
            for depth in (6, 12, None):
                for leaf in (1, 10):
                    row = {
                        "protocole": proto,
                        "pli": i,
                        "max_depth": str(depth),
                        "min_leaf": leaf,
                        "n_train": len(a),
                        "n_val": len(b),
                        "val_benins": int((y.iloc[b] == 0).sum()),
                        "val_malveillants": int((y.iloc[b] == 1).sum()),
                        "captures_communes": len(set(g.iloc[a]) & set(g.iloc[b])),
                    }
                    if y.iloc[a].nunique() == 2 and y.iloc[b].nunique() == 2:
                        m = model(depth, leaf).fit(X.iloc[a], y.iloc[a])
                        row["f1_macro"] = f1_score(y.iloc[b], m.predict(X.iloc[b]), average="macro")
                    rows.append(row)

    cv = pd.DataFrame(rows)
    cv.to_csv(D / "cv.csv", index=False)
    pd.DataFrame(folds).to_csv(D / "index_plis.csv", index=False)

    # 2. Sélection des hyperparamètres exclusivement sur les plis groupés valides
    grp = cv[cv.protocole == "groupe"].dropna(subset=["f1_macro"])
    assert len(grp), "Aucun pli groupé avec les deux classes : voir le plan B"
    depth_s, leaf = grp.groupby(["max_depth", "min_leaf"])["f1_macro"].mean().idxmax()
    depth, leaf = None if depth_s == "None" else int(depth_s), int(leaf)

    # 3. Seuil sur prédictions hors pli (groupées), donc sans toucher aux évaluations
    oof_y, oof_p = [], []
    for a, b in protos["groupe"]:
        if y.iloc[a].nunique() == 2:
            m = model(depth, leaf).fit(X.iloc[a], y.iloc[a])
            oof_y += list(y.iloc[b])
            oof_p += list(m.predict_proba(X.iloc[b])[:, 1])
    thr = ml.best_threshold(oof_y, oof_p)
    thr = min(thr, 1.0)
    (D / "config_figee.json").write_text(
        json.dumps({"max_depth": depth, "min_leaf": leaf, "seuil": thr}, indent=2),
        encoding="utf-8",
    )

    # 4. Entraînement final sur train et évaluation unique sur initial / inédit / inconnu
    m = model(depth, leaf).fit(X, y)
    envs = {
        "initial": load_split("val"),
        "inedit": load_split("env"),
        "inconnu": load_split("unknown"),
    }
    res, curves = [], {}
    for nom, e in envs.items():
        p = m.predict_proba(e[NUM + CAT])[:, 1]
        curves[nom] = (e.y, p)
        res.append({
            "environnement": nom,
            "brier": brier_score_loss(e.y, p),
            **binary_metrics(e.y, (p >= thr).astype(int)),
        })
    pd.DataFrame(res).to_csv(D / "environnements.csv", index=False)

    # 5. Courbes précision-rappel et calibration
    plt.figure()
    for nom, (yy, p) in curves.items():
        if yy.nunique() == 2:
            pr, rc, _ = precision_recall_curve(yy, p)
            plt.plot(rc, pr, label=nom)
    plt.xlabel("Rappel")
    plt.ylabel("Précision")
    plt.legend()
    savefig(D.parent / "figures" / "pr.png")

    plt.figure()
    plt.plot([0, 1], [0, 1], "k--", lw=0.7)
    for nom, (yy, p) in curves.items():
        if yy.nunique() == 2:
            frac, mean = calibration_curve(yy, p, n_bins=10)
            plt.plot(mean, frac, marker="o", label=nom)
    plt.xlabel("Probabilité prédite")
    plt.ylabel("Fréquence observée")
    plt.legend()
    savefig(D.parent / "figures" / "calibration.png")

    # 6. Dérive des variables numériques (PSI par rapport à train)
    pd.DataFrame([
        {"variable": c, **{f"psi_{n}": psi(tr[c], envs[n][c]) for n in ("inedit", "inconnu")}}
        for c in NUM
    ]).to_csv(D / "derive_psi.csv", index=False)


if __name__ == "__main__":
    main()

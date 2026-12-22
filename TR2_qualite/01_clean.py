import numpy as np, pandas as pd
from src.common import load_split, plt, savefig
from src.data import NUM, CAT
from src.utils import out_dir, dump_env

def diagnose(df):
    rows = []
    for c in NUM + CAT:
        s = df[c]
        num = c in NUM
        rows.append({"variable": c, "manquants_%": 100 * s.isna().mean(),
            "infinis": int(np.isinf(s.astype(float)).sum()) if num else 0,
            "negatifs": int((s.astype(float) < 0).sum()) if num else 0,
            "modalites": int(s.nunique()),
            "min": s.min() if num else None, "mediane": s.median() if num else None,
            "max": s.max() if num else None})
    return pd.DataFrame(rows)

def clean(df):
    """Règles fixes, sans statistique apprise : infini ou négatif devient manquant."""
    df = df.copy()
    for c in NUM:
        x = pd.to_numeric(df[c], errors="coerce").astype(float)
        df[c] = x.where(np.isfinite(x) & (x >= 0))
    return df

def main():
    D = out_dir("TR2_qualite"); dump_env("TR2_qualite")
    df = load_split("train")
    diagnose(df).to_csv(D / "qualite_avant.csv", index=False)
    c = clean(df); diagnose(c).to_csv(D / "qualite_apres.csv", index=False)
    pd.DataFrame([{"lignes": len(df),
        "doublons_exacts_variables": int(c.duplicated(NUM + CAT + ["y"]).sum()),
        "vecteurs_a_etiquettes_contradictoires": int((c.groupby(NUM + CAT, dropna=False)["y"].nunique() > 1).sum()),
        "benins": int((c.y == 0).sum()), "malveillants": int((c.y == 1).sum())}]).to_csv(D / "qualite_resume.csv", index=False)
    np.log1p(c[NUM]).hist(figsize=(10, 8), bins=40); savefig(D.parent / "figures" / "distributions_log1p.png")
    corr = c[NUM].corr(method="spearman")
    corr.to_csv(D / "correlations.csv")
    plt.figure(figsize=(8, 7)); plt.imshow(corr, vmin=-1, vmax=1, cmap="coolwarm"); plt.colorbar()
    plt.xticks(range(len(NUM)), NUM, rotation=90); plt.yticks(range(len(NUM)), NUM)
    savefig(D.parent / "figures" / "correlation_spearman.png")

if __name__ == "__main__":
    main()

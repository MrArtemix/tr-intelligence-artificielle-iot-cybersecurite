"""01_corpus.py. Chargement, déduplication et partitionnement du corpus SMS."""
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from src import tr5
from src.utils import ROOT, load_config, out_dir


def main():
    cfg = load_config()
    D = out_dir("TR5_spam")

    if (D / "partitions_sms.csv").exists():
        raise SystemExit("Partitions TR5 déjà figées.")

    # Chargement
    rows = [
        l.rstrip("\n").split("\t", 1)
        for l in open(ROOT / cfg["data"]["sms"], encoding="utf-8")
    ]
    df = pd.DataFrame(
        [r for r in rows if len(r) == 2],
        columns=["label", "text"]
    )
    df["y"] = (df.label == "spam").astype(int)

    # Gabarits de campagne (quasi-doublons)
    df["campagne"] = df.text.map(tr5.campaign_key)

    # Partitionnement stratifié par gabarit
    df["fold"] = -1
    sgk = StratifiedGroupKFold(5, shuffle=True, random_state=cfg["seed"])
    for i, (_, idx) in enumerate(sgk.split(df, df.y, df.campagne)):
        df.loc[idx, "fold"] = i

    # fold 0 → test, fold 1 → val, folds 2-4 → train
    df["split"] = df.fold.map({0: "test", 1: "val"}).fillna("train")

    # Vérification : chaque gabarit reste dans une seule partition
    max_splits = df.groupby("campagne").split.nunique().max()
    assert max_splits == 1, f"Un gabarit s'étale sur {max_splits} partitions !"

    # Statistiques du corpus
    pd.DataFrame([{
        "messages": len(df),
        "ham": int((df.y == 0).sum()),
        "spam": int(df.y.sum()),
        "doublons_exacts": int(df.text.duplicated().sum()),
        "gabarits_uniques": df.campagne.nunique(),
        "messages_dans_gabarit_repete": int(df.campagne.duplicated(keep=False).sum()),
    }]).to_csv(D / "corpus_stats.csv", index=False)

    # Effectifs par partition et classe
    df.groupby(["split", "label"]).size().reset_index(name="n").to_csv(
        D / "effectifs_partitions.csv", index=False
    )

    # Partitions (id + split uniquement)
    df.reset_index(names="id")[["id", "split"]].to_csv(
        D / "partitions_sms.csv", index=False
    )

    # Corpus complet compressé
    df.to_csv(ROOT / "data" / "sms.csv.gz", index=False, compression="gzip")

    print("01_corpus.py terminé.")
    print(df.groupby(["split", "label"]).size())


if __name__ == "__main__":
    main()

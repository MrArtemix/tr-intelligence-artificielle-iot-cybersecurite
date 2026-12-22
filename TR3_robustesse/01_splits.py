"""A lancer EN PREMIER (tâche T0). Crée le jeu échantillonné et les partitions figées.

Sorties : data/dataset.csv.gz, data/partitions.csv, data/effectifs_bruts.csv, data/effectifs_partitions.csv
Lancement (depuis la racine) : PYTHONPATH=. python TR3_robustesse/01_splits.py
"""
import pandas as pd
from src.data import read_conn_log
from src.utils import ROOT, load_config, get_logger


def main():
    cfg, log = load_config(), get_logger("TR3_robustesse")
    target = ROOT / "data" / "partitions.csv"
    if target.exists():
        raise SystemExit("partitions.csv existe déjà : partitions figées.")
    n, seed, parts, avant = cfg["sampling"]["max_per_capture_per_class"], cfg["seed"], [], []
    for role, names in cfg["captures"].items():
        for name in names:
            d = read_conn_log(ROOT / cfg["data"]["iot23"] / f"{name}.labeled", name)
            avant.append(d.groupby(["capture", "y"]).size())
            d = pd.concat([g.sample(min(len(g), n), random_state=seed) for _, g in d.groupby("y")])
            d["role"] = role
            parts.append(d)
    df = pd.concat(parts, ignore_index=True).sort_values(["capture", "ts", "uid"]).reset_index(drop=True)
    rank = df.groupby("capture").cumcount() / df.groupby("capture")["ts"].transform("size")
    c = cfg["chrono_split"]
    b = [-1, c["train"], c["train"] + c["val"], c["train"] + c["val"] + c["test_tr2"], 1.01]
    df["split"] = pd.cut(rank, b, labels=["train", "val", "test_tr2", "test_tr4"], right=True).astype(str)
    df.loc[df.role != "dev", "split"] = df["role"]
    assert not df.duplicated(["capture", "uid"]).any(), "clé capture+uid dupliquée"
    df.to_csv(ROOT / "data" / "dataset.csv.gz", index=False)
    df[["capture", "uid", "split"]].to_csv(target, index=False)
    pd.concat(avant).rename("flux_avant_echantillonnage").to_csv(ROOT / "data" / "effectifs_bruts.csv")
    tab = df.groupby(["split", "y"]).size().unstack(fill_value=0)
    tab.to_csv(ROOT / "data" / "effectifs_partitions.csv")
    df.groupby(["capture", "split", "y"]).size().unstack(fill_value=0).to_csv(
        ROOT / "data" / "effectifs_partitions_par_capture.csv")
    log.info("\n%s", tab)


if __name__ == "__main__":
    main()

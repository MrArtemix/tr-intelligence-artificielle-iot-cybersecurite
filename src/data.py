"""Lecture des journaux Zeek étiquetés d'IoT-23 et listes de variables."""
import pandas as pd


def read_conn_log(path, capture, nrows=None):
    """Lit un conn.log.labeled. Les 3 dernières colonnes sont séparées par des espaces."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#fields"):
                cols = line.split()[1:]
                break
    df = pd.read_csv(path, sep=r"\s+", comment="#", names=cols, na_values=["-"],
                     nrows=nrows, engine="c", low_memory=False)
    # La capture 34-1 nomme la dernière colonne « det_label » : on harmonise.
    df = df.rename(columns={"det_label": "detailed-label"})
    df["capture"] = capture
    df["y"] = df["label"].str.lower().str.startswith("malicious").astype(int)
    return df


# Identifiants et étiquettes : jamais en entrée du modèle
LEAK_COLS = ["ts", "uid", "id.orig_h", "id.resp_h", "id.orig_p", "tunnel_parents",
             "local_orig", "local_resp", "label", "detailed-label", "capture", "y"]
NUM = ["duration", "orig_bytes", "resp_bytes", "missed_bytes", "orig_pkts",
       "orig_ip_bytes", "resp_pkts", "resp_ip_bytes", "id.resp_p"]
CAT = ["proto", "service", "conn_state", "history"]

"""TR1 : constructeur de flux « maison » et agrégats par équipement et fenêtre."""
import numpy as np, pandas as pd


def flows_from_packets(pk, idle=15.0, active=120.0):
    """Méthode 2 : flux bidirectionnels depuis le CSV TShark (IPv4, TCP/UDP)."""
    pk = pk.dropna(subset=["ip.src", "ip.dst"]).copy()
    pk["sport"] = pk["tcp.srcport"].fillna(pk["udp.srcport"])
    pk["dport"] = pk["tcp.dstport"].fillna(pk["udp.dstport"])
    pk = pk.dropna(subset=["sport", "dport"]).sort_values("frame.time_epoch", kind="stable")
    a = pk["ip.src"] + ":" + pk["sport"].astype(int).astype(str)
    b = pk["ip.dst"] + ":" + pk["dport"].astype(int).astype(str)
    pk["key"] = np.where(a < b, a + "|" + b, b + "|" + a) + "|" + pk["ip.proto"].astype(int).astype(str)
    state, ids, n = {}, [], 0
    for key, t in zip(pk["key"], pk["frame.time_epoch"]):
        s = state.get(key)                      # (id, début, dernier paquet)
        if s is None or t - s[2] > idle or t - s[1] > active:
            n += 1
            s = (n, t, t)
        state[key] = (s[0], s[1], t)
        ids.append(s[0])
    pk["flow_id"] = ids
    pk["iat"] = pk.groupby("flow_id")["frame.time_epoch"].diff()
    first_src = pk.groupby("flow_id")["ip.src"].transform("first")
    pk["fwd"] = (pk["ip.src"] == first_src).astype(int)
    pk["bwd_len"] = pk["frame.len"] * (1 - pk["fwd"])
    f = pk.groupby("flow_id").agg(
        key=("key", "first"), start=("frame.time_epoch", "min"), end=("frame.time_epoch", "max"),
        pkts=("frame.len", "size"), bytes=("frame.len", "sum"), len_mean=("frame.len", "mean"),
        len_std=("frame.len", "std"), iat_mean=("iat", "mean"), iat_std=("iat", "std"),
        fwd_ratio=("fwd", "mean"), bwd_bytes=("bwd_len", "sum"))
    f["duration_s"] = f["end"] - f["start"]
    f["bytes_per_s"] = f["bytes"] / f["duration_s"].where(f["duration_s"] > 0)
    return f.reset_index()


def window_features(pk, seconds):
    """Niveau équipement/fenêtre (10 s et 60 s)."""
    pk = pk.dropna(subset=["ip.src"]).copy()
    pk["window"] = (pk["frame.time_epoch"] // seconds).astype("int64")
    pk["dport"] = pk["tcp.dstport"].fillna(pk["udp.dstport"])
    syn = pk["tcp.flags.syn"].astype(str).str.lower().isin(["1", "true", "1.0"])
    ack = pk["tcp.flags.ack"].astype(str).str.lower().isin(["1", "true", "1.0"])
    pk["syn_only"] = (syn & ~ack).astype(int)
    return pk.groupby(["ip.src", "window"]).agg(
        pkts=("frame.len", "size"), bytes=("frame.len", "sum"),
        n_dst=("ip.dst", "nunique"), n_dport=("dport", "nunique"),
        syn_ratio=("syn_only", "mean")).reset_index()

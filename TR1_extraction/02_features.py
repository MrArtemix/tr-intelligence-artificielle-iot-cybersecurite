"""TR1. Construction des flux et des caractéristiques.

Entrée  : TR1_extraction/results/packets.csv et sample.pcap (produits par 01_tshark.sh)
Sorties : flows_maison.csv, flows_nfstream.csv, comparaison_methodes.csv,
          fenetres_10s.csv, fenetres_60s.csv, comparaison_fenetres.csv, atypiques.csv,
          run.log, environment.json
Lancement (depuis la racine) : PYTHONPATH=. python TR1_extraction/02_features.py
"""
import time, psutil, pandas as pd
from nfstream import NFStreamer
from src import tr1
from src.utils import load_config, out_dir, dump_env, get_logger, set_seed


def main():
    cfg, D, log = load_config(), out_dir("TR1_extraction"), get_logger("TR1_extraction")
    set_seed(cfg["seed"]); dump_env("TR1_extraction"); proc = psutil.Process()
    pk = pd.read_csv(D / "packets.csv")
    log.info("packets.csv : %d paquets", len(pk))
    perf = []

    def mesure(nom, fn):
        r0, t0 = proc.memory_info().rss, time.perf_counter()
        res = fn()
        perf.append({"methode": nom, "temps_s": time.perf_counter() - t0,
                     "delta_rss_Mo": (proc.memory_info().rss - r0) / 1e6, "flux": len(res),
                     "paquets": int(res.filter(regex="^(pkts|bidirectional_packets)$").sum().iloc[0])})
        return res

    f = cfg["flows"]
    maison = mesure("maison", lambda: tr1.flows_from_packets(pk, f["idle_timeout_s"], f["active_timeout_s"]))
    # NFStream : mêmes délais ; accounting_mode=0 = octets comptés sur la longueur de trame (couche liaison)
    nf = mesure("nfstream", lambda: NFStreamer(source=str(D / "sample.pcap"),
        idle_timeout=f["idle_timeout_s"], active_timeout=f["active_timeout_s"],
        accounting_mode=0, statistical_analysis=True, n_dissections=20).to_pandas())
    maison.to_csv(D / "flows_maison.csv", index=False); nf.to_csv(D / "flows_nfstream.csv", index=False)
    pd.DataFrame(perf).to_csv(D / "comparaison_methodes.csv", index=False)
    rows = []
    for w in f["windows_s"]:
        wf = tr1.window_features(pk, w)
        wf.to_csv(D / f"fenetres_{w}s.csv", index=False)
        d = wf.drop(columns=["ip.src", "window"]).describe().T.assign(fenetre_s=w, lignes=len(wf))
        rows.append(d)
    pd.concat(rows).to_csv(D / "comparaison_fenetres.csv")
    num = maison.select_dtypes("number").drop(columns=["flow_id", "start", "end"])
    q1, q3 = num.quantile(.25), num.quantile(.75)
    out = ((num < q1 - 1.5 * (q3 - q1)) | (num > q3 + 1.5 * (q3 - q1))).mean()
    out.rename("part_atypiques_IQR").to_csv(D / "atypiques.csv")
    tls = ((pk["tcp.dstport"] == 443) | (pk["tcp.srcport"] == 443)).mean()
    log.info("Part des paquets sur le port 443 : %.4f ; terminé", tls)


if __name__ == "__main__":
    main()

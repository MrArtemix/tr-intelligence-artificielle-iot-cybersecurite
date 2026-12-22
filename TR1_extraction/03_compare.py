"""TR1. Comparaison fine des deux méthodes d'extraction et analyse de la fragmentation.

Entrées  : results/flows_maison.csv, results/flows_nfstream.csv, results/head.pcap, results/sample.pcap
Sorties  : results/appariement_flux.csv   un flux par ligne, valeurs des deux méthodes côte à côte
           results/flux_differents.csv    flux dont au moins une grandeur diffère
           results/sensibilite_politique.csv  NFStream avec d'autres délais (effet de la politique)
           results/fragments.csv          fragments IP de head.pcap, par destination
           figures/*.png                  figures du rapport
Lancement (depuis la racine) : PYTHONPATH=. python TR1_extraction/03_compare.py
"""
import io, subprocess
import numpy as np, pandas as pd
from nfstream import NFStreamer
from src.common import plt, savefig
from src.utils import ROOT, load_config, out_dir

D = out_dir("TR1_extraction")
FIG = ROOT / "TR1_extraction" / "figures"


def canon(a, ap, b, bp, proto):
    x, y = f"{a}:{int(ap)}", f"{b}:{int(bp)}"
    return (x + "|" + y if x < y else y + "|" + x) + "|" + str(int(proto))


def appariement():
    m = pd.read_csv(D / "flows_maison.csv")
    n = pd.read_csv(D / "flows_nfstream.csv")
    n["key"] = [canon(*r) for r in n[["src_ip", "src_port", "dst_ip", "dst_port", "protocol"]].itertuples(index=False)]
    # rang d'apparition du flux pour une même clé (une clé peut donner plusieurs flux successifs)
    m["rang"] = m.sort_values("start").groupby("key").cumcount()
    n["rang"] = n.sort_values("bidirectional_first_seen_ms").groupby("key").cumcount()
    # sens « aller » de la méthode maison : émetteur du premier paquet, déduit de fwd_ratio impossible ;
    # on le reconstruit depuis packets.csv
    pk = pd.read_csv(D / "packets.csv").dropna(subset=["ip.src"])
    pk["sport"] = pk["tcp.srcport"].fillna(pk["udp.srcport"]); pk["dport"] = pk["tcp.dstport"].fillna(pk["udp.dstport"])
    pk = pk.dropna(subset=["sport", "dport"]).sort_values("frame.time_epoch", kind="stable")
    pk["key"] = [canon(*r) for r in pk[["ip.src", "sport", "ip.dst", "dport", "ip.proto"]].itertuples(index=False)]
    premier = pk.groupby("key").first()  # premier paquet de la clé (suffit : rang 0)
    j = m.merge(n, on=["key", "rang"], how="outer", indicator=True, suffixes=("_maison", "_nf"))
    j["src_maison"] = j["key"].map(premier["ip.src"].astype(str) + ":" + premier["sport"].astype(int).astype(str))
    j.loc[j["rang"] > 0, "src_maison"] = np.nan  # premier paquet connu seulement pour le rang 0
    j["src_nf"] = j["src_ip"].astype(str) + ":" + j["src_port"].astype("Int64").astype(str)
    out = pd.DataFrame({
        "cle": j["key"], "rang": j["rang"], "presence": j["_merge"].astype(str),
        "debut_epoch": j["start"], "pkts_maison": j["pkts"], "pkts_nf": j["bidirectional_packets"],
        "octets_maison": j["bytes"], "octets_nf": j["bidirectional_bytes"],
        "duree_s_maison": j["duration_s"], "duree_s_nf": j["bidirectional_duration_ms"] / 1000,
        "part_aller_maison": j["fwd_ratio"], "part_aller_nf": j["src2dst_packets"] / j["bidirectional_packets"],
        "emetteur_maison": j["src_maison"], "emetteur_nf": j["src_nf"],
        "syn_nf": j["bidirectional_syn_packets"], "application_nf": j["application_name"],
        "fin_de_flux_nf": j["expiration_id"]})
    out["ecart_pkts"] = out.pkts_maison - out.pkts_nf
    out["ecart_octets"] = out.octets_maison - out.octets_nf
    out["ecart_duree_ms"] = ((out.duree_s_maison - out.duree_s_nf) * 1000).round(3)
    out["sens_inverse"] = ~np.isclose(out.part_aller_maison, out.part_aller_nf)
    out.to_csv(D / "appariement_flux.csv", index=False)
    diff = out[(out.presence != "both") | (out.ecart_pkts != 0) | (out.ecart_octets != 0)
               | (out.ecart_duree_ms.abs() > 1) | out.sens_inverse]
    diff.to_csv(D / "flux_differents.csv", index=False)
    return out, diff


def sensibilite(cfg):
    """Même extracteur NFStream, autres politiques : montre que l'écart vient de la politique, pas de l'outil."""
    rows = []
    for idle, active in [(cfg["idle_timeout_s"], cfg["active_timeout_s"]), (5, 120), (60, 120), (120, 1800)]:
        f = NFStreamer(source=str(D / "sample.pcap"), idle_timeout=idle, active_timeout=active,
                       accounting_mode=0).to_pandas()
        rows.append({"idle_s": idle, "active_s": active, "flux": len(f),
                     "paquets": int(f.bidirectional_packets.sum()),
                     "flux_1_paquet": int((f.bidirectional_packets == 1).sum()),
                     "duree_mediane_s": float(f.bidirectional_duration_ms.median() / 1000)})
    pd.DataFrame(rows).to_csv(D / "sensibilite_politique.csv", index=False)


def fragments():
    cmd = ["tshark", "-r", str(D / "head.pcap"), "-Y", "ip.flags.mf==1 || ip.frag_offset>0", "-T", "fields",
           "-E", "header=y", "-E", "separator=,", "-e", "ip.dst", "-e", "ip.proto", "-e", "ip.frag_offset",
           "-e", "ip.flags.mf", "-e", "frame.len"]
    fr = pd.read_csv(io.StringIO(subprocess.run(cmd, capture_output=True, text=True).stdout))
    fr["rang_fragment"] = np.where(fr["ip.frag_offset"] == 0, "premier",
                                   np.where(fr["ip.flags.mf"].astype(str) == "True", "intermediaire", "dernier"))
    t = fr.groupby(["ip.dst", "ip.proto", "rang_fragment"]).agg(fragments=("frame.len", "size"),
                                                               octets=("frame.len", "sum")).reset_index()
    t.to_csv(D / "fragments.csv", index=False)
    return fr


CINQ = {  # flux étudiés en détail (choisis après lecture de appariement_flux.csv et fragments.csv)
    "F1 inondation UDP fragmentée": ("192.168.1.195", 44924, "74.91.117.248", 5376, 17),
    "F2 canal IRC de commande": ("192.168.1.195", 53332, "185.244.25.235", 6667, 6),
    "F3 SYN au port source 0": ("192.168.1.195", 0, "66.67.61.168", 63798, 6),
    "F4 inondation TCP vers le port 80": ("192.168.1.195", 65279, "123.59.209.185", 80, 6),
    "F5 synchronisation NTP": ("192.168.1.195", 123, "147.231.100.5", 123, 17),
}


def cinq_flux(cfg):
    """Nombre de flux et de paquets produits pour chacun des 5 flux, selon la méthode et la politique."""
    sans_reass = D / "sample_sans_reassemblage.pcap"
    subprocess.run(["tshark", "-o", "ip.defragment:FALSE", "-r", str(D / "head.pcap"), "-Y",
                    "ip && (tcp || udp) && !icmp", "-F", "pcap", "-w", str(sans_reass)], capture_output=True)
    variantes = {"maison_15_120": None}
    for nom, src, idle, active in [("nfstream_15_120", D / "sample.pcap", 15, 120),
                                   ("nfstream_5_120", D / "sample.pcap", 5, 120),
                                   ("nfstream_120_1800", D / "sample.pcap", 120, 1800),
                                   ("nfstream_sans_reassemblage_15_120", sans_reass, 15, 120)]:
        f = NFStreamer(source=str(src), idle_timeout=idle, active_timeout=active, accounting_mode=0).to_pandas()
        f["cle"] = [canon(*r) for r in f[["src_ip", "src_port", "dst_ip", "dst_port", "protocol"]].itertuples(index=False)]
        variantes[nom] = f
    m = pd.read_csv(D / "flows_maison.csv")
    rows, txt = [], []
    for nom, (a, ap, b, bp, pr) in CINQ.items():
        k = canon(a, ap, b, bp, pr)
        r = {"flux": nom, "cle": k}
        mm = m[m.key == k]
        r["maison_15_120_flux"], r["maison_15_120_paquets"], r["maison_15_120_octets"] = len(mm), int(mm.pkts.sum()), int(mm.bytes.sum())
        for v, f in variantes.items():
            if f is None:
                continue
            ff = f[f.cle == k]
            r[f"{v}_flux"], r[f"{v}_paquets"], r[f"{v}_octets"] = len(ff), int(ff.bidirectional_packets.sum()), int(ff.bidirectional_bytes.sum())
            if v == "nfstream_15_120" and len(ff):
                r["application_nfstream"] = ff.application_name.iloc[0]
        rows.append(r)
        port = "udp" if pr == 17 else "tcp"
        filtre = f"ip.addr=={a} && ip.addr=={b} && {port}.port=={ap} && {port}.port=={bp}"
        cmd = ["tshark", "-r", str(D / "head.pcap"), "-Y", filtre, "-T", "fields", "-e", "frame.number",
               "-e", "frame.time_relative", "-e", "ip.src", "-e", "ip.dst", "-e", f"{port}.srcport",
               "-e", f"{port}.dstport", "-e", "frame.len", "-e", "ip.frag_offset", "-e", "tcp.flags.str"]
        res = subprocess.run(cmd, capture_output=True, text=True).stdout.splitlines()
        txt += [f"### {nom}", "$ tshark -r TR1_extraction/results/head.pcap -Y \"" + filtre + "\" -T fields ...",
                f"{len(res)} trames ; 5 premières :"] + res[:5] + [""]
    pd.DataFrame(rows).to_csv(D / "cinq_flux.csv", index=False)
    (D / "cinq_flux_tshark.txt").write_text("\n".join(txt), encoding="utf-8")
    sans_reass.unlink()


def figures(cfg):
    pk = pd.read_csv(D / "packets.csv")
    t0 = pk["frame.time_epoch"].min()
    fig, ax = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True)
    for a, w in zip(ax, cfg["windows_s"]):
        wf = pd.read_csv(D / f"fenetres_{w}s.csv")
        wf = wf[wf["ip.src"] == "192.168.1.195"]
        a.plot((wf.window * w - t0) / 3600, wf.syn_ratio, lw=.6)
        a.set_ylabel(f"ratio SYN ({w} s)")
    ax[-1].set_xlabel("heures depuis le premier paquet")
    fig.suptitle("Ratio de SYN sans ACK émis par 192.168.1.195, fenêtres de 10 s et de 60 s")
    savefig(FIG / "fenetres_syn.png")

    m = pd.read_csv(D / "flows_maison.csv")
    plt.figure(figsize=(7, 4))
    plt.hist(np.log10(m.pkts), bins=50)
    plt.xlabel("log10(nombre de paquets par flux)"); plt.ylabel("nombre de flux")
    plt.title("Distribution de la taille des flux (méthode maison)")
    savefig(FIG / "distribution_flux.png")

    a = pd.read_csv(D / "appariement_flux.csv")
    plt.figure(figsize=(5, 5))
    plt.loglog(a.octets_maison, a.octets_nf, ".", ms=3)
    lim = [a.octets_maison.min(), a.octets_maison.max()]
    plt.plot(lim, lim, "k--", lw=.7)
    plt.xlabel("octets par flux, méthode maison"); plt.ylabel("octets par flux, NFStream")
    plt.title("Accord entre les deux méthodes (6 375 flux)")
    savefig(FIG / "accord_methodes.png")


def main():
    cfg = load_config()["flows"]
    out, diff = appariement()
    sensibilite(cfg)
    fragments()
    cinq_flux(cfg)
    figures(cfg)
    print(f"{len(out)} flux appariés ; {len(diff)} flux différents")


if __name__ == "__main__":
    main()

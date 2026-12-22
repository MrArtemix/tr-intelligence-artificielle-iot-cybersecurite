#!/usr/bin/env bash
# TR1, Extraction des champs élémentaires avec editcap et TShark.
# Usage (depuis la racine) : bash TR1_extraction/01_tshark.sh data/raw/<capture>.pcap
set -euo pipefail
PCAP="${1:?Usage: bash TR1_extraction/01_tshark.sh <pcap>}"
D=TR1_extraction/results; mkdir -p "$D"
# 1) Les 200 000 premières trames (réduire à 1-50000 si la machine est lente)
editcap -F pcap -r "$PCAP" "$D/head.pcap" 1-200000
# 2) IPv4 + TCP/UDP, hors ICMP (les erreurs ICMP embarquent un en-tête TCP/UDP qui fausserait les ports)
tshark -r "$D/head.pcap" -Y "ip && (tcp || udp) && !icmp" -F pcap -w "$D/sample.pcap"
# 3) Un paquet par ligne ; occurrence=f garde la première valeur (en-tête externe)
tshark -r "$D/sample.pcap" -T fields -E header=y -E separator=, -E quote=d -E occurrence=f \
  -e frame.number -e frame.time_epoch -e frame.len -e ip.src -e ip.dst -e ip.len -e ip.proto \
  -e tcp.srcport -e tcp.dstport -e udp.srcport -e udp.dstport \
  -e tcp.flags.syn -e tcp.flags.ack -e tcp.len -e udp.length > "$D/packets.csv"
tshark -v | head -1 > "$D/tshark_version.txt"
# 4) Empreintes (sha256sum sous Linux, shasum sous macOS)
if command -v sha256sum >/dev/null; then sha256sum "$PCAP" "$D/sample.pcap"; else shasum -a 256 "$PCAP" "$D/sample.pcap"; fi > "$D/sha256.txt"
echo "OK : $(($(wc -l < "$D/packets.csv") - 1)) paquets dans $D/packets.csv"

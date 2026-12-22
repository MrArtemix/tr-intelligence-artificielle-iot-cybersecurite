#!/usr/bin/env bash
# Télécharge les données brutes publiques dans data/raw/ et vérifie leurs empreintes.
# Usage, depuis la racine : bash outils/telecharger_donnees.sh
set -euo pipefail
B=https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios
mkdir -p data/raw/iot23
for c in CTU-IoT-Malware-Capture-1-1 CTU-IoT-Malware-Capture-3-1 CTU-IoT-Malware-Capture-8-1 \
         CTU-IoT-Malware-Capture-20-1 CTU-IoT-Malware-Capture-21-1 CTU-IoT-Malware-Capture-34-1 \
         CTU-IoT-Malware-Capture-42-1 CTU-Honeypot-Capture-4-1 CTU-Honeypot-Capture-5-1; do
  [ -s "data/raw/iot23/$c.labeled" ] || curl -fL "$B/$c/bro/conn.log.labeled" -o "data/raw/iot23/$c.labeled"
done
c=CTU-Honeypot-Capture-7-1   # Somfy : le journal est dans un sous-dossier
[ -s "data/raw/iot23/$c.labeled" ] || curl -fL "$B/$c/Somfy-01/bro/conn.log.labeled" -o "data/raw/iot23/$c.labeled"
(cd data/raw/iot23 && sha256sum -c SHA256SUMS.txt)
# PCAP de TR1 (capture 34-1, environ 120 Mo)
P=data/raw/2018-12-21-15-50-14-192.168.1.195.pcap
[ -s "$P" ] || curl -fL "$B/CTU-IoT-Malware-Capture-34-1/2018-12-21-15-50-14-192.168.1.195.pcap" -o "$P"
echo "92ec7e2f6658ee4b007d0b816986c46cc0338bc5e2bec6ceaaca566c695e4699  $P" | sha256sum -c
# Corpus SMS de TR5 (sinon : page UCI du corpus 228, bouton « Download »)
if [ ! -s data/raw/SMSSpamCollection ]; then
  curl -fL https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip -o data/raw/sms_spam.zip
  (cd data/raw && unzip -o sms_spam.zip SMSSpamCollection readme)
fi
echo "Données prêtes dans data/raw/"

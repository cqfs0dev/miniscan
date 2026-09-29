FROM python:3.12-slim

# Outils reseau de reference et utilitaires pour COMPARER avec miniscan.
# (ncat est fourni par nmap ; nc par netcat-openbsd)
RUN apt-get update && apt-get install -y --no-install-recommends \
      nmap netcat-openbsd dnsutils curl iputils-ping net-tools traceroute git tcpdump iproute2 openssl whois \
    && rm -rf /var/lib/apt/lists/*

# Dependances Python utilisees au fil du cours.
RUN pip install --no-cache-dir requests dnspython mmh3 pyyaml

# Outils optionnels (a ajouter si tu veux reproduire certains TP de comparaison) :
#   - whatweb  : apt-get install -y whatweb          (fingerprinting web)
#   - dirb     : apt-get install -y dirb             (fournit /usr/share/wordlists/dirb/common.txt)
#   - gobuster / ffuf / nuclei : binaires Go, a installer via "go install" ou depuis leurs releases.
# Pour l'essentiel, les wordlists fournies dans ./wordlists/ suffisent aux exercices miniscan.

CMD ["sleep", "infinity"]

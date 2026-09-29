# miniscan/config.py
# Configuration centralisee (voir module 16). Alimentee par la CLI / l'environnement / un fichier.
from dataclasses import dataclass

@dataclass
class ScanConfig:
    timeout: float = 1.0          # delai par sonde (secondes)
    rate: float = 20.0            # debit modere par defaut (module 10)
    concurrency: int = 200        # nombre de sondes simultanees
    max_hosts: int = 1024         # garde-fou anti scan massif (module 02)
    user_agent: str = "miniscan/0.1 (labo pedagogique)"

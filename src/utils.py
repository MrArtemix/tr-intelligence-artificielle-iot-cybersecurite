"""Utilitaires communs à tous les TR : chemins, configuration, journal, environnement."""
import json, logging, os, platform, random, sys
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_config():
    return yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)


def out_dir(tr):
    d = ROOT / tr / "results"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_logger(tr):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(out_dir(tr) / "run.log")])
    return logging.getLogger(tr)


def _ram_go():
    """Mémoire vive totale en Go (utile pour interpréter les latences)."""
    try:
        import psutil
        return round(psutil.virtual_memory().total / 1e9, 2)
    except Exception:
        return None


def dump_env(tr):
    pkgs = ["numpy", "pandas", "scipy", "scikit-learn", "matplotlib", "nfstream", "joblib", "psutil"]
    env = {"python": sys.version, "os": platform.platform(), "cpu": os.cpu_count(),
           "processeur": platform.processor() or platform.machine(), "ram_Go": _ram_go()}
    for p in pkgs:
        try:
            env[p] = version(p)
        except PackageNotFoundError:
            env[p] = "absent"
    (out_dir(tr) / "environment.json").write_text(json.dumps(env, indent=2))

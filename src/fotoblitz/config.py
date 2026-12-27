"""Configurações do programa em %APPDATA%\\FotoBlitz\\config.json (pastas recentes, avisos vistos)."""
import json
import os
from pathlib import Path

MAX_RECENT = 8
DEFAULTS = {"recentes": [], "aviso_premarcadas_visto": False}


def config_dir() -> Path:
    override = os.environ.get("FOTOBLITZ_CONFIG_DIR")
    if override:
        return Path(override)
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "FotoBlitz"


def config_path() -> Path:
    return config_dir() / "config.json"


def load() -> dict:
    cfg = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}
    try:
        data = json.loads(config_path().read_text(encoding="utf-8"))
        if isinstance(data, dict):
            cfg.update({k: v for k, v in data.items() if k in DEFAULTS and type(v) is type(DEFAULTS[k])})
    except (OSError, ValueError):
        pass
    return cfg


def save(cfg: dict) -> None:
    try:
        config_dir().mkdir(parents=True, exist_ok=True)
        config_path().write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass  # sem permissão: o programa segue funcionando, só não lembra


def add_recent(path) -> None:
    cfg = load()
    p = str(Path(path))
    rec = [r for r in cfg["recentes"] if os.path.normcase(r) != os.path.normcase(p)]
    cfg["recentes"] = [p] + rec[: MAX_RECENT - 1]
    save(cfg)


def premark_notice_seen() -> bool:
    return bool(load()["aviso_premarcadas_visto"])


def set_premark_notice_seen() -> None:
    cfg = load()
    cfg["aviso_premarcadas_visto"] = True
    save(cfg)

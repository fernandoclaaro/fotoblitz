"""Calibra os limiares (borrada/escura e parecidas) com as decisões que a pessoa já tomou.

Uso:  python scripts/calibrar.py "C:\\caminho\\da\\pasta"

Lê `_revisao.csv` (linhas `decisao;arquivo`, do revisor antigo) ou as decisões do
`.fotoblitz/`. Não grava nada na pasta e não copia fotos: só imprime um relatório.
Para cada limiar candidato mostra quantas fotos cairiam no grupo e quantas delas a
pessoa MANTEVE (falso positivo) ou APAGOU.
"""
import pickle
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fotoblitz.analysis.runner import analyze_photo
from fotoblitz.analysis.similar import find_similar
from fotoblitz.core.scan import scan_folder

BLUR = [20, 40, 60, 80, 100]
DARK = [15, 25, 35]
DIST = [4, 6, 8]


def decisions(root: Path) -> dict[str, str]:
    out = {}
    csv = root / "_revisao.csv"
    if csv.exists():
        for line in csv.read_text(encoding="utf-8-sig").splitlines():
            d, _, name = line.partition(";")
            if name:
                out[name] = "apagar" if d in ("apagar", "apagada") else d
    st = root / ".fotoblitz" / "decisoes.jsonl"
    if st.exists():
        import json
        for line in st.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                out[row["rel"]] = "apagar" if row["d"] in ("apagar", "apagada") else row["d"]
            except (ValueError, KeyError):
                pass
    return out


def _one(p):
    return p, analyze_photo(p, None)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(sys.argv[1])
    cache = Path(sys.argv[2]) if len(sys.argv) > 2 else None  # opcional: arquivo para guardar a análise
    dec = decisions(root)
    photos = scan_folder(root, False)
    print(f"{len(photos)} fotos; decisões: {dict(Counter(dec.get(p.rel, 'sem decisão') for p in photos))}", flush=True)
    data = {}
    if cache and cache.exists():
        data = pickle.loads(cache.read_bytes())
    todo = [p for p in photos if p.rel not in data]
    with ProcessPoolExecutor() as pool:
        for i, (p, d) in enumerate(pool.map(_one, todo, chunksize=8), 1):
            data[p.rel] = (p, d)
            if i % 200 == 0:
                print(f"  analisadas {i}/{len(todo)}", flush=True)
    if cache:
        cache.write_bytes(pickle.dumps(data))

    def report(name, rels):
        c = Counter(dec.get(r, "sem decisão") for r in rels)
        n = len(rels)
        kept = c.get("manter", 0)
        pct = f"{kept * 100 / n:.0f}%" if n else "-"
        print(f"  {name:<28} {n:5d} fotos   mantidas {kept:4d} ({pct})   apagadas {c.get('apagar', 0):4d}   sem decisão {c.get('sem decisão', 0):4d}")

    print("\nBorradas (nitidez < X):")
    for b in BLUR:
        report(f"BLUR_MAX={b}", [r for r, (_, d) in data.items() if d.get("nitidez") is not None and d["nitidez"] < b])
    print("\nEscuras (brilho < X):")
    for k in DARK:
        report(f"DARK_MAX={k}", [r for r, (_, d) in data.items() if d.get("brilho") is not None and d["brilho"] < k])
    print("\nPrints:")
    report("print", [r for r, (_, d) in data.items() if d.get("print")])
    print("\nParecidas (distância ≤ X, até 10 s):")
    items = [(p, d["phash"], d["ts"]) for p, d in data.values() if d.get("phash")]
    for m in DIST:
        report(f"max_distance={m}", [p.rel for g in find_similar(items, max_distance=m) for p in g])


if __name__ == "__main__":
    main()

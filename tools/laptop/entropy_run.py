"""SP 800-90B-style assessment of the jitter source on this machine, idle and under load (gap 13, Mistral's point 1).

Runs entropy.assess() twice: once with the machine as quiet as possible, once while LOAD busy processes keep the
other cores working. Writes both results, with this machine's details, to entropy_results/<date>.json and prints
the entropy per raw sample (min over estimators and runs) for each condition. Saves no calibration and touches no
profile. For a full NIST comparison, also run NIST's ea_non_iid tool on the raw dump it writes.
Run from the repository:  python3 tools/laptop/entropy_run.py --load 5
"""
import argparse, json, multiprocessing as mp, os, sys, time
import numpy as np
sys.path.insert(0, os.getcwd())
import entropy


def spin(stop):
    x = 0
    while not stop.is_set():
        x = (x * 1103515245 + 12345) & 0xFFFFFFFF


def run(label, runs, n):
    lines = []
    cal = entropy.assess(runs=runs, n=n, report=lambda s: (lines.append(s), print(f"[{label}] {s}", flush=True)))
    return {"condition": label, "assessed_h": cal["assessed_h"], "fold": cal["fold"],
            "delta_log2": cal["delta_log2"], "estimators": cal["estimators"], "seconds": cal["seconds"], "log": lines}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--load", type=int, default=5)
    ap.add_argument("--runs", type=int, default=4); ap.add_argument("--samples", type=int, default=1_000_000)
    a = ap.parse_args()
    os.makedirs("entropy_results", exist_ok=True)
    out = {"machine": entropy.machine_id(), "cpu_count": os.cpu_count(), "date": time.strftime("%Y-%m-%d %H:%M:%S")}
    np.save(os.path.join("entropy_results", "raw_lsbs_idle.npy"), entropy.raw_lsbs(1_000_000).astype(np.uint8))
    out["idle"] = run("idle", a.runs, a.samples)
    stop = mp.Event(); procs = [mp.Process(target=spin, args=(stop,)) for _ in range(a.load)]
    for p in procs: p.start()
    try:
        time.sleep(2)
        out["load"] = run(f"load x{a.load}", a.runs, a.samples)
    finally:
        stop.set()
        for p in procs: p.join()
    path = os.path.join("entropy_results", time.strftime("%Y%m%d_%H%M%S") + ".json")
    json.dump(out, open(path, "w"), indent=1)
    for k in ("idle", "load"):
        r = out[k]; print(f"{r['condition']}: {r['assessed_h']} bits per raw sample, fold {r['fold']}, "
                          f"delta 2^{r['delta_log2']}", flush=True)
    print(f"written: {path} (raw LSB dump for NIST's tool: entropy_results/raw_lsbs_idle.npy)")


if __name__ == "__main__":
    main()

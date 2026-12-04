
import subprocess
import time
import csv
import statistics
import gzip
import shutil
import os
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent

def load_env(path):
    if not path.exists():
        raise FileNotFoundError(f".env not found: {path}")

    for line in path.read_text().splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        key, separator, value = line.partition("=")

        if not separator:
            continue

        key = key.strip()
        value = value.strip().strip('"').strip("'")

        os.environ[key] = value


load_env(SCRIPT_DIR / ".env")

# =====================================
# CONFIGURATION
# =====================================

PROJECTS = {
    "CRACO": {
        "path": Path(os.environ["CRACO_PATH"]).expanduser(),
        "output": os.getenv("CRACO_OUTPUT", "build"),
    },
    "VITE": {
        "path": Path(os.environ["VITE_PATH"]).expanduser(),
        "output": os.getenv("VITE_OUTPUT", "build"),
    },
}

RUNS = int(os.getenv("RUNS", "7"))

RESULTS_DIR = SCRIPT_DIR / "benchmark-results"
LOG_DIR = RESULTS_DIR / "logs"

RESULTS_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

TIME_CSV = RESULTS_DIR / "build-time.csv"
SIZE_CSV = RESULTS_DIR / "build-size.csv"

# =====================================
# SIZE MEASUREMENT
# =====================================

def measure_size(output_dir):
    if not output_dir.is_dir():
        raise FileNotFoundError(
            f"Output directory not found: {output_dir}"
        )

    files = [
        f for f in output_dir.rglob("*")
        if f.is_file() and f.suffix.lower() != ".map"
    ]

    total_size = 0
    js_size = 0
    css_size = 0
    js_css_gzip = 0
    js_chunks = 0

    for file in files:
        content = file.read_bytes()
        size = len(content)

        total_size += size

        if file.suffix.lower() == ".js":
            js_size += size
            js_css_gzip += len(gzip.compress(content, mtime=0))
            js_chunks += 1

        elif file.suffix.lower() == ".css":
            css_size += size
            js_css_gzip += len(gzip.compress(content, mtime=0))

    return {
        "files": len(files),
        "total_bytes": total_size,
        "js_bytes": js_size,
        "css_bytes": css_size,
        "js_css_gzip_bytes": js_css_gzip,
        "js_chunks": js_chunks,
    }


def kb(value):
    return round(value / 1024, 2)


# =====================================
# BUILD
# =====================================

def run_build(name, config, round_name):
    project = config["path"]

    print(f"\n[{name}] Round {round_name}")

    if not project.is_dir():
        raise FileNotFoundError(project)

    log_file = LOG_DIR / f"{name}-{round_name}.log"

    start = time.perf_counter()

    with log_file.open("w") as log:
        process = subprocess.run(
            ["npm", "run", "build"],
            cwd=project,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
        )

    duration = time.perf_counter() - start

    if process.returncode != 0:
        print(f"  FAILED: {duration:.2f}s")
        print(f"  Log: {log_file}")
        raise RuntimeError(f"{name} build failed")

    output_dir = project / config["output"]
    size = measure_size(output_dir)

    print(f"  Build time: {duration:.2f}s")
    print(f"  Total size: {kb(size['total_bytes'])} KB")
    print(f"  JS size: {kb(size['js_bytes'])} KB")
    print(f"  CSS size: {kb(size['css_bytes'])} KB")
    print(f"  JS + CSS gzip: {kb(size['js_css_gzip_bytes'])} KB")
    print(f"  JS chunks: {size['js_chunks']}")

    return duration, size


# =====================================
# WARM-UP
# =====================================

print("\n========== WARM-UP ==========")

for name, config in PROJECTS.items():
    run_build(name, config, "warmup")


# =====================================
# BENCHMARK
# =====================================

time_results = {name: [] for name in PROJECTS}
size_results = {}

time_rows = []
size_rows = []

names = list(PROJECTS)

for i in range(1, RUNS + 1):
    print(f"\n========== ROUND {i} ==========")

    order = names if i % 2 else names[::-1]

    for name in order:
        duration, size = run_build(
            name,
            PROJECTS[name],
            str(i),
        )

        time_results[name].append(duration)
        size_results[name] = size

        time_rows.append([
            name,
            i,
            round(duration, 3),
        ])

        size_rows.append([
            name,
            i,
            size["files"],
            size["total_bytes"],
            size["js_bytes"],
            size["css_bytes"],
            size["js_css_gzip_bytes"],
            size["js_chunks"],
        ])


# =====================================
# SAVE CSV
# =====================================

with TIME_CSV.open("w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Project", "Round", "Duration (seconds)"])
    writer.writerows(time_rows)

with SIZE_CSV.open("w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "Project",
        "Round",
        "Files",
        "Total Bytes",
        "JS Bytes",
        "CSS Bytes",
        "JS CSS Gzip Bytes",
        "JS Chunks",
    ])
    writer.writerows(size_rows)


# =====================================
# SUMMARY
# =====================================

print("\n========== FINAL RESULTS ==========")

for name, times in time_results.items():
    print(f"\n{name}")
    print(f"  Average: {statistics.mean(times):.2f}s")
    print(f"  Median: {statistics.median(times):.2f}s")

print("\n========== FINAL BUILD SIZE ==========")

for name, size in size_results.items():
    print(f"\n{name}")
    print(f"  Total: {kb(size['total_bytes'])} KB")
    print(f"  JS: {kb(size['js_bytes'])} KB")
    print(f"  CSS: {kb(size['css_bytes'])} KB")
    print(f"  JS + CSS Gzip: {kb(size['js_css_gzip_bytes'])} KB")
    print(f"  Files: {size['files']}")
    print(f"  JS chunks: {size['js_chunks']}")

print("\nCSV files:")
print(TIME_CSV)
print(SIZE_CSV)

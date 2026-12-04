# Build Benchmark: Webpack (CRACO) vs Vite

This benchmark compares production build performance of Marine's Internal Project on two toolchains:

- **CRACO**: the current Create React App + CRACO (webpack) setup
- **Vite**: the migrated Vite setup

It runs `npm run build` on both projects several times, then records:

- **Build time**: wall-clock duration of each build
- **Build size**: total output size, JS size, CSS size, gzipped JS + CSS size, file count, and JS chunk count. Source maps (`.map`) are excluded.

## Requirements

- Python 3.8 or newer. The script uses only the standard library, so there is nothing to `pip install`.
- Node.js and npm
- Local checkouts of both projects, each with dependencies installed (`npm install` or `npm ci`) and a working `npm run build`

## Notes

Before you start this benchmark, please duplicate the current folder and rename it with prefix `-vite`. In `-vite` folder, checkout the branch to `chore-build-size-and-time-optimization` and do `yarn install --frozen-lock`

## Setup

1. Copy the example env file:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` with the paths on your machine:

   ```env
   CRACO_PATH=/Users/your-name/path/to/project
   CRACO_OUTPUT=build

   VITE_PATH=/Users/your-name/path/to/project-vite
   VITE_OUTPUT=build

   RUNS=7
   ```

### Environment variables

| Variable       | Required | Default | Description                                                                 |
| -------------- | -------- | ------- | --------------------------------------------------------------------------- |
| `CRACO_PATH`   | Yes      | –       | Absolute path to the CRACO/webpack project root (where `package.json` is). `~` is allowed. |
| `CRACO_OUTPUT` | No       | `build` | Build output folder, relative to `CRACO_PATH`.                              |
| `VITE_PATH`    | Yes      | –       | Absolute path to the Vite project root. `~` is allowed.                     |
| `VITE_OUTPUT`  | No       | `build` | Build output folder, relative to `VITE_PATH`. Vite's default is `dist`, so set this to match `build.outDir` in `vite.config`. |
| `RUNS`         | No       | `7`     | Number of measured rounds (the warm-up build is extra).                     |

> **Note:** The `.env` parser does not support inline comments. Write `RUNS=7`, not `RUNS=7 # rounds`, or the script will fail to parse the number. Full-line comments that start with `#` are fine.

## Running

From this folder:

```bash
python3 benchmark.py
```

What happens:

1. **Warm-up**: each project is built once and the result is discarded. This fills OS file caches and tool caches so the first measured round is not penalised.
2. **Benchmark rounds**: each round builds both projects. The order alternates every round (CRACO → Vite, then Vite → CRACO) so neither tool always benefits from running second.
3. **Summary**: the average and median build time, plus the final build size, are printed for each project.

If a build fails, the script stops and prints the path of that build's log.

### Tips for fair results

- Close heavy apps (IDE indexing, browsers, Docker) and keep the machine plugged in.
- Make sure both projects are on equivalent commits and use the same dependency versions where they overlap.
- Use the median as the headline number, since it is less affected by outlier rounds than the average.

## Output

Everything is written to `benchmark-results/`, which is git-ignored:

```
benchmark-results/
├── build-time.csv      # Project, Round, Duration (seconds)
├── build-size.csv      # Project, Round, Files, Total/JS/CSS bytes, JS+CSS gzip bytes, JS chunks
└── logs/
    ├── CRACO-warmup.log
    ├── CRACO-1.log
    ├── VITE-warmup.log
    ├── VITE-1.log
    └── ...
```

Each log holds the full stdout/stderr of one `npm run build`. The CSV files are overwritten on every run, so copy them elsewhere if you want to keep previous results.


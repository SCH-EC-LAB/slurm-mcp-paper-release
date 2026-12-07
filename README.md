# Auditing a Slurm MCP Tool That LLM Agents Call: A Single-Cluster, Single-Model Case Study

Release accompanying the article: manuscript sources, de-identified data, the fixed task set with its prompts and grader, the analysis and build scripts, and the census of public Slurm MCP projects that the article cites as reference [9].

Authors: 박영욱 (first author), 박평진, 양제파 (corresponding author).

- Repository: https://github.com/SCH-EC-LAB/slurm-mcp-paper-release
- Archived copy: https://doi.org/10.5281/zenodo.24919621 (cite this DOI for the data and the census)
- Server studied: SCH-EC-LAB/slurm-mcp, v0.4.2 (commit 15c9fff48d7ccd96e1abffef827f63e390cf8a07)

## Contents

| Path | What |
|---|---|
| `paper/` | Manuscript, one Markdown file per section, and the figures. The reference list is at the end of `02-related-work.md` |
| `build/build.py` | Typesets the manuscript (IEEEtran, two columns), reports the page count, and checks table and figure numbering, first-citation order, and unresolved references. Output goes to `build/out/` |
| `build/merge.py` | Merges the sections into one Markdown file and a docx |
| `build/make_tables.py`, `build/tables.tex` | Builds Tables IV and V from the result files. `--check` compares them with the manuscript tables, recomputes the rates and intervals of Table III from its counts, and checks the numbers in the abstract |
| `build/make_fig_audit.py` | Fig. 3, counted from `data/audit-reanalysis-20261130/`; also recomputes the bundle bootstrap interval of Section IV-A |
| `build/make_fig_pass.py` | Fig. 4, from `data/decided-20261013/decided.json` |
| `build/make_fig_arch.py`, `build/make_fig_design.py` | Figs. 1 and 2 (no data input) |
| `build/make_fig_daily.py` | Fig. 5. Its input (the per-account time series) is withheld, so this script is here for inspection only |
| `build/renumber_refs.py` | Checks that references are numbered in first-citation order |
| `data/` | Seven result files; see `DATA.md`, section "Release data" |
| `tasks/`, `prompts/`, `grader/` | The fixed task set, the prompts, and the grader of the controlled comparison; see "Task set, prompts, and grader" below |
| `control-files.sha256.tsv` | Original SHA256 and size of the 102 files under `tasks/`, `prompts/`, and `grader/`, as measured on the lab control node |
| `census/` | The census [9]: protocol, queries, per-repository verdicts, evidence excerpts, and scripts; see `census/README.md` |
| `DATA.md` | Where each number in the manuscript comes from, with SHA256 hashes of the source files. Mostly in Korean |
| `MANIFEST.tsv` | Size and SHA256 of every file in this release |

## What is not here

Raw Slurm accounting, GPU telemetry, trial transcripts, and per-trial tables are withheld because they name accounts and jobs. In `data/audit-reanalysis-20261130/per_decision.jsonl` the `user` field holds the paper's account labels (U1–U5), and the correspondence to accounts is not published. The raw outputs of the census scan are withheld as well (`census/README.md`).

## Rebuilding

Needs Python 3.9 or later. The figure scripts need matplotlib; typesetting needs pandoc, tectonic, and pdfinfo (poppler).

```bash
# Tables IV and V against the result files, Table III recomputed, abstract numbers checked
python3 build/make_tables.py --decided data/decided-20261013/decided.json --ifl data/ifl-20261013/summary.json \
    --sens data/sensitivity-pinned-queue-20261114/sensitivity.json --c1 data/c1.json --check

# Fig. 3 and the bundle bootstrap (verifies the input hashes first)
python3 build/make_fig_audit.py

# Fig. 4
python3 build/make_fig_pass.py data/decided-20261013/decided.json

# Typeset and count pages
python3 build/build.py paper
```

`python3 build/renumber_refs.py --check` currently exits 1: references [46] to [48] are not in first-citation order. This is known and left as is in this version.

## Task set, prompts, and grader

- `tasks/`: the 40 fixed, author-written tasks of the controlled comparison, one JSON file per task for each condition (`tool/`, `notool/`), with the overview `TASKSET.md` and the generator `taskset.py`.
- `prompts/`: the system prompt and the task prompts T0 to T3, each in a `full` and a `payload` form, without hints and, under `hint/`, with hints.
- `grader/rescore.py`: the rescorer behind the symmetric grading in the article. It re-grades stored trials, which are withheld.
- `grader/task_wording_20261114.py`: a one-off check of the prompt wording. It needs the lab's `final-20261030` build directory and cannot be run from this release alone.

These 102 files were copied from the lab control node on 2026-12-07, and `control-files.sha256.tsv` lists their original hashes. Three of them are de-identified: the node hostnames in the two system prompts are replaced by `node-a`, `node-b`, and `node-c`, and a home-directory prefix is removed from two paths in `task_wording_20261114.py`. See `DATA.md`, section "Task set, prompts, and grader".

## License

MIT (`LICENSE`), copyright (c) 2026 SCH-EC-LAB. It applies to the scripts, data, task set, prompts, grader, and manuscript files in this release. The files under `census/scan-20261006/evidence/` are excerpts from third-party public repositories and remain under the licenses of the repositories they came from.

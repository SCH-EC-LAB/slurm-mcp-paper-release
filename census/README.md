# Census of public Slurm MCP projects (reference [9])

Collected on 2026-10-06. `CENSUS_README.md` (Korean) describes what was counted, how candidates were collected and filtered, and the results. `READING_PROTOCOL.md` is the reading protocol.

## Included

| Path | What |
|---|---|
| `CENSUS_README.md`, `READING_PROTOCOL.md` | Method and protocol |
| `recall_set_20261006.txt` | The independent list used for the recall check |
| `census-20261006/queries.jsonl`, `census-20261006/split_queries.jsonl` | The collection queries |
| `agg-final/in_scope.tsv` | The per-repository verdicts for the 1,080 repositories that were read, with evidence and notes |
| `agg-final/summary.json` | The counts the article reports |
| `scan-20261006/evidence/` | 1,038 files of matched lines (path, line number, tags, text) from the code scan, one file per repository |
| `slurm_mcp_*.py`, `sg_query.py` | The collection, scan, triage, and aggregation scripts. They call the GitHub API through the `gh` command with the caller's own login and hold no credentials |

## Withheld

The raw outputs of collection and scanning (candidate lists, repository metadata tables, scan tables, logs) are withheld because they contain the collector's private-repository search hits. The final verdicts are in `agg-final/in_scope.tsv`. The reading batches, the two manual corrections that `CENSUS_README.md` calls `overrides`, and the evidence of the follow-up scans are not included either; their outcome is already in `in_scope.tsv`.

## Notes

- The evidence files are excerpts from third-party public repositories as they were on 2026-10-06. They remain under the licenses of those repositories, and they contain whatever those lines contain (example addresses, sample hostnames, maintainers' names).
- One maintainer email address in `agg-final/in_scope.tsv` is replaced by `<email withheld>`. Apart from that and one line of `CENSUS_README.md`, every file here is byte-identical to the working copy.

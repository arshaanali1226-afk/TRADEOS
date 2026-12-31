# TradeOS
Paper trading research and development history through December 31, 2026. The ₹1,000 daily net target on ₹10,000 is an unproven research objective. No live execution.

## Start in Codex
Open the cloned folder and paste this prompt.

> Read AGENTS.md, CONTEXT.md and CODEX_PROMPT.md. Inspect prepare_git.py, setup_tradeos.py and master/restore_originals.py. Run python prepare_git.py from the repository root. Review master/VERSION_HISTORY.md, master/MASTER_CODEX_PROMPT.md and master/MISSING_FILES.md for history. Continue the first frozen paper experiment in CODEX_PROMPT.md using a separate working copy. Preserve prior forecasts and the pending JTO observation. Report results, tests and gaps. Never deploy or use credentials.

## Repository layout
Python 3 and about 2 GB of free space are recommended for restoration. On Windows use a short checkout path. The Git entry point is prepare_git.py. It expands the shared data blocks, then calls setup_tradeos.py to check the original snapshot and reconstruct 67 files offline. Re-running verifies existing files. Keep personal data, API keys, and new work out of this public snapshot.

- active/TradeOS contains the frozen December 31 checkpoint with paper ledger, models, tests and event capture.
- source contains historical scripts and documents by version. SOURCE_INDEX.csv identifies duplicates by hash.
- archive contains 5,994 shared data blocks grouped into parts for transport. The restored originals include 41 historical ZIPs.
- master/manifests indexes experiments, datasets, indicators and versions. master/originals includes dashboards and transcripts.
- site preserves the hosted dashboard text and version reference. Its source archive was unavailable. See master/MISSING_FILES.md for remaining gaps.
- history contains prior handoff notes for reference. The Git startup instructions here supersede the original ZIP extraction steps.

Historical simulation results provide no guarantee of future returns. Review legacy code before running it.

## Exact original checkout
Run `python restore_exact.py` once in a clean clone with Git and Python 3.9+ available. Allow 3 GB free. It runs the offline restore above and reconstructs the original 8,517 tracked files in a separate local repository under `original_project/`. It checks Git tree `ed7a3f2ecbb21e557391b8e51843d57a0543a7ae` and original commit `625202b48353020974b46e34a2ba5234083134d4`. No download, external push or strategy execution is required. The transport layout keeps the original README and ignore file in reference/.

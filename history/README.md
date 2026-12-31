# TradeOS Master Migration
Snapshot 31 December 2026. Paper research only.

## Start here
1. Unzip this master ZIP to a private working directory.
2. Run `python restore_originals.py --verify-only` (Python 3 standard library; offline).
3. Run `python restore_originals.py` to reconstruct every original file in a fresh restored_originals/ folder. You need ~1.11 GB free for restored files, plus room for later working copies. Use a different destination with --destination PATH. Existing files are not overwritten. Do not execute archive code before reviewing it.
4. Open AGENTS.md and MASTER_CODEX_PROMPT.md. Give Codex the extracted package and this prompt. Read VERSION_HISTORY.md and docs/RESEARCH_FINDINGS.md before starting work.

## Why source ZIPs are stored as objects
The 41 original ZIP archives overlap heavily. Rather than nest more than a gigabyte of repeated compressed bytes in a new ZIP, the package stores their exact ZIP header/data/footer chunks once, keyed by SHA-256 under objects/. archive_recipes.json records their original byte sequence. Restoration is lossless; it includes original ZIP metadata and yields the exact original SHA-256 and byte length. Individual standalone files are directly readable in originals/. All archive payloads were read to CRC verification, and reconstructed archive byte streams compared to the original SHA-256. No strategy code was executed.

## Inventory
- manifests/FILE_INVENTORY.csv: Library provenance and hashes of original files.
- manifests/ARCHIVE_MEMBERS.csv and UNIQUE_MEMBERS.csv: every non-directory member and unique content by SHA-256; repeated members are deduplicated in the latter, not discarded.
- manifests/DATA_INVENTORY.csv: unique candidates spanning market data, trade/fill ledgers, database files, features and experiment outputs; physical CSV lines minus header, not necessarily logical rows, and not a raw data total.
- manifests/VERSION_HISTORY.csv: observed archive names, counts and documentary paths.
- manifests/EVIDENCE_INDEX.csv and docs/evidence/: historical documents indexed by SHA-256 (convenience copies).
- manifests/EXPERIMENT_REGISTRY.csv: deduplicated candidate report/result files, not a validated per-run register.
- manifests/INDICATOR_REGISTRY.csv: unique Python source files with lexical indicator/feature mentions, not proof of runtime activity.
- MISSING_FILES.md: unavailable or incomplete material and scope of verification.

Never sum duplicated or derived data as independent raw observations. No claims of live readiness or profitability.

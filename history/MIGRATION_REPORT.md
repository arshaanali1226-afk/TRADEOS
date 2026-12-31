# Migration verification report
- 67 original files recovered (63 named TradeOS/NIFTY/archive plus four tutorial transcript copies); 1,108,861,159 original bytes.
- 41 exact ZIP archives reconstructed from recipes and compared SHA-256 against original byte streams. 7,862 non-directory member occurrences, 1,287 unique member contents, 614 dataset-like content hashes, 121 unique candidate experiment/report artifacts, 96 unique historical evidence documents. Four transcript names represent two distinct contents; both original copies retained.
- No archive member read/CRC errors; original byte size checked against Library metadata. Restore verifier tests every original file from the package objects and direct files.
- Dataset count is an inventory of file contents, including derived features, reports and database snapshots, not unique candles or trade records. Active runtime indicator count and performance are not independently verified.
- No trading, broker connection, paid service, hosted deployment or strategy execution was performed. Historical code and results remain unmodified.
- Storage choice: lossless exact-byte segment deduplication, requiring the included Python restoration utility. Original source archives not directly nested as complete ZIPs to avoid unnecessarily large transfer.

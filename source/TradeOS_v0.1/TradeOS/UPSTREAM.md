# Upstream review and integration map

No third-party repository code was copied or vendored. GitHub cloning was attempted with TLS verification enabled and failed due to a certificate chain error. Do not disable TLS checks. The base engine uses installed pandas and NumPy, with original implementations of common formulas; it does not claim parity with external packages.

| Upstream | Reviewed status | Integration boundary |
|---|---|---|
| [Pandas TA Classic](https://github.com/xgboosted/pandas-ta-classic) | README declares MIT; optional Python adapter written, not runtime tested | Feature provider |
| [TA-Lib Python](https://github.com/TA-Lib/ta-lib-python) | Optional Python adapter written, not runtime tested; verify package and native library license at pinned release | Feature provider |
| [VectorBT](https://github.com/polakowo/vectorbt) | README declares Apache 2.0 with Commons Clause; not unrestricted for resale | Separate optional research runner; not implemented |
| [Freqtrade](https://github.com/freqtrade/freqtrade) | GPL project; verify exact version before distribution | Separate dry-run process; not integrated |
| [Freqtrade strategies](https://github.com/freqtrade/freqtrade-strategies) | GPL-3.0 per GitHub; no strategy copied | Study examples; review license and causal behavior before reuse |
| [Smart Money Concepts](https://github.com/joshyattridge/smart-money-concepts) | Not installed; verify exact license and inspect future-bar dependence before use | Experimental features, deferred |
| [Microsoft Qlib](https://github.com/microsoft/qlib) | Not installed; verify exact license and data requirements | Optional offline ML research, deferred |
| [QuantConnect LEAN](https://github.com/QuantConnect/Lean) | Apache-2.0 per GitHub | Alternative engine, deferred |

Do not enable live trading, clone unreviewed strategy code into the engine or interpret backtest output as trading advice. Pin versions with hashes after approved retrieval, review source and dependencies, and compare optional indicator outputs on fixed fixtures.

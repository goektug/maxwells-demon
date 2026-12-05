# How the measured entropy sets the fold

The tool picks the smallest XOR fold that reaches δ ≤ 2^-64 per conversation, assuming independent raw bits. With `--nist`, the lower of our estimate and NIST's is used. A lower measurement costs speed, not safety, until about 0.508 bits per raw bit; below that, the tool refuses.

| Min-entropy per raw bit | Fold chosen | δ per conversation | Margin to 2^-64 | Key generation time vs fold 16 |
| --- | --- | --- | --- | --- |
| 0.85 (about a perfect coin on these estimators) | 32 | 2^-83.1 | 19.1 bits | 2.0× |
| 0.834 (NIST tool, test machine) | 32 | 2^-78.2 | 14.2 bits | 2.0× |
| 0.817 (our estimators, test machine) | 32 | 2^-73.4 | 9.4 bits | 2.0× |
| 0.75 | 40 | 2^-77.1 | 13.1 bits | 2.5× |
| 0.7 | 40 | 2^-65.6 | 1.6 bits | 2.5× |
| 0.6 | 56 | 2^-73.2 | 9.2 bits | 3.5× |
| 0.5 | none up to 64: refused | – | – | – |
| 0.4 | none up to 64: refused | – | – | – |
| 0.3 (floor) | none up to 64: refused | – | – | – |

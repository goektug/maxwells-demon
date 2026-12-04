# Maxwell's Demon

**Website: [goektug.github.io/maxwells-demon](https://goektug.github.io/maxwells-demon/)**

## Changelog

### 2026-12-04 (v3.1): per-machine randomness assessment and a tag cross-check

Prompted by Mistral's second review (Mistral AI, Le Chat, 2026; see *Acknowledgements* at the end). The scheme and its wire format are unchanged (version 3).

- **`mdemon.py assess`** measures each machine's timing noise once and stores a calibration in the profile. It uses seven of the ten SP 800-90B estimators, written from the standard in `entropy.py`; on identical data they match NIST's own tool (collision 0.836918 vs 0.836919, compression 0.846120 vs 0.846124, the rest within 0.0001). From the result it derives the health-test cutoffs and the smallest XOR fold that reaches δ ≤ 2^-64 per conversation, and prints the bound and the margin for every fold.
- **A gate before every secret.** `setup`, `receive` and `send` refuse to run without a calibration made on this machine. Each time, they recompute the cutoffs and fold from the stored min-entropy (stored cutoffs are never trusted) and re-measure the source (up to 3 tries). If it has degraded, they refuse. The continuous health tests still run on every block and stop the generator if it fails.
- **The calibrated fold on the test machine is 32** (it was 16): δ ≤ 2^-73 per conversation instead of 2^-29.6. One-time keys take about twice as long to make.
- **Finding: the assessment is capped by the estimators, not the source.** NIST's tool scores a perfect coin at about 0.85 bits per bit (0.847 on a million fair bits), and our jitter scores 0.82–0.85. So the δ bound is pessimistic by construction.
- **`tests/test_tags.py`** checks the tags against an independent plain-Python implementation: 2,030 random inputs up to 196 kB, 528 extreme keys and data, 16,288 single-bit forgeries, and the exact best forger on a small prime (it never beats (L + 1)/p). Two planted arithmetic bugs are caught; random inputs alone miss the first.
- **`tests/test_assess.py`** checks the estimators on sources with known entropy. It also checks that the gate refuses stuck, biased, correlated and periodic sources, a calibration from another machine, and an entropy below the floor. Finally, it demonstrates the blind spot: a deterministic source that looks random passes everything.
- **Fix:** the public matrix A is now generated in chunks through the same calibrated health tests. Before, it used a cruder test, and at fold 32 it ran out of memory.
- **How to verify:** a one-command check with the community lattice estimator, for reviewers (see below).
- **Pre-registered exponential test, current rule** (`experiments/ea_decide.py`, rule fixed before the runs). All 4 runs at 10³ were solved in 2–7 min and all 4 at 9³ in 1.6–5.5 min: **not exponential**. A slab-by-slab patch attack (`experiments/ea_patch.py`) solved 8³ in 42 s, 9³ in 97 s and 10³ in 557 s.
- **Frustrated Ising automaton** (`experiments/ea_frustration.py`, `experiments/ea_frustrated_decide.py`). In an Ising model, frustration means bonds that cannot all be satisfied at once; in Equation Automata it means cells that receive both a 0 and a 1 in one step, so the write order decides them. The von Neumann gate H controls it: at H = 1, 23–28% of cells are decided by write order, against 14% for the original. The frustrated rule (B = 12, H = 1) resists the solver far longer at every size, and its own pre-registered test is reported below. Its pre-registered intermediate-size test **favours polynomial**: 10 to 50 times harder than the original, but not exponential. A fourth pre-registered test at p = sigmoid(1/√2), the fully anisotropic 2D regime with 45% conflicted cells, is also polynomial (median 186 s at 100²). Across both 2D densities, the local growth exponent rises with lattice size, from about 1.0–1.2 to about 1.6–1.75; whether that continues is open.
- **Experiment: running Equation Automata backwards** (`experiments/ea_inversion.py`). 2D is not one-way: a SAT solver inverts 32 × 32 lattices in seconds, and every lattice falls into a short cycle. 3D and 4D slow the solver by large factors; in 3D the cost turns steep beyond 7³, but full-size lattices (100² to 100⁴) could not be attacked here and are listed as an open problem. Hardness tracks density near 0.5, not the first-order points. Includes an open challenge. See *Experiment* below.

### 2026-12-04: security proofs and a randomness threat model

Prompted by an outside review from Mistral's Le Chat assistant (Mistral AI, Le Chat, 2026; see *Acknowledgements* at the end). No change to the scheme or its wire format (still version 3).

- **Proofs (textbook, Section 7).** Theorem 1: confidentiality from decision-LWE, with the explicit bound Adv ≤ 128·ε(n, n) + n_b·ε(n, n + 128) + 2δ. Lemma: the exact forgery bound of the one-time tags, including how their 61-bit keys are read. Theorem 2: an attacker who controls the network gains only the tag-forgery odds on top. Insiders and composable models are listed as open.
- **Dual attack estimated** (`tools/params.py`). It is slightly cheaper than the primal attack, so the estimate drops from 2^182 / 2^165 to **2^180 classical, 2^163.5 quantum**.
- **Randomness threat model (textbook, Section 5.5).** Under independent raw bits, δ ≤ 2^-29.6 per conversation with the current 16-fold XOR, or 2^-78 with a 32-fold XOR. The section covers which attackers the health tests catch and which they don't: a bias down to about 0.68 bits per sample goes unnoticed.
- **Textbook PDF** rebuilt with typeset formulas; the previous export showed raw LaTeX.
- README and website updated to match.

### First public release

The scheme (wire format version 3), command-line tool, attack suite, memory scan, textbook and project page.

## How it works

1. **Meet once.** Sender and Maxwell's Demon share a block of physical randomness in person. It is only used to prove who is talking.
2. **Fix the public matrix A.** Maxwell's Demon generates it once from physical noise and tags it with the pre-shared secret, so no one can later swap in a matrix with a hidden trapdoor.
3. **Maxwell's Demon makes a one-time key:** a small secret S and noise E, publishes B = A·S + E, and tags B with the pre-shared secret.
4. **The sender checks both tags.** A wrong tag means something was swapped in transit: stop.
5. **The sender draws fresh key material K** from timing noise.
6. **Each 2-bit symbol of K goes onto an Ising critical point:** 45°, 135°, 225° or 315° on a circle (±2β_c on the Mercator globe).
7. **The sender seals and tags:** symbols hidden in noisy lattice blocks, message padded with K plus an inner tag, the whole envelope tagged with the pre-shared secret.
8. **Maxwell's Demon checks the outer tag first.** Anything that fails is never decrypted.
9. **Maxwell's Demon sorts the noise away** with S, reads which quarter of the circle each value is in, recovers K, removes the pad and checks the inner tag.
10. **Maxwell's Demon forgets:** it delivers the message and wipes S, K and the used pieces of the pre-shared secret. That key never answers again.

## Requirements

Linux and Python 3.10 or newer with numpy (`pip install numpy`). The code locks secrets in RAM, which needs root or a raised limit (`ulimit -l unlimited`); without it the code still runs, but secrets could be swapped to disk.

The scheme, the command-line tool and the tests need only numpy. The research code needs more: `tools/params.py` needs mpmath; the experiments need numba, python-sat and scipy (`pip install mpmath numba python-sat scipy`); `tools/validate_lattice.py` needs fpylll.

## Try it in one minute

```bash
python3 example.py            # one complete conversation on one machine
python3 tests/test_attacks.py # 21 attack, robustness and memory checks (about 2.5 minutes)
python3 tests/test_tags.py    # tags against an independent implementation (about 20 seconds)
python3 tests/test_assess.py  # the randomness assessment and its gate (about 30 seconds)
python3 tests/memscan.py      # search the process memory for leftover secrets
```

The first run generates the public matrix from physical noise, which takes about a minute. The library uses the test machine's default calibration; the command-line tool below insists on one made on your machine.

## How to use it between two people

The command-line tool `mdemon.py` does everything. Keys and envelopes are ordinary files that you move over any channel: e-mail, chat, a USB stick. Each person keeps a **profile**: a folder holding `psk.bin` (the pre-shared secret), `journal.txt` (which conversations are used up), `public_A.npy`, `public_A.tag` and `calibration.json` (this machine's randomness assessment).

### 0. Assess each machine, once

```bash
python3 mdemon.py assess --profile ~/maxwell
```

This measures the machine's timing noise for about 40 seconds. It then prints the min-entropy, the health-test cutoffs, and the bound δ with its margin for each XOR fold, and saves the calibration. A machine that cannot reach δ ≤ 2^-64 per conversation is refused. If you ran NIST's `ea_non_iid` tool on this machine, add `--nist <its result>` and the lower value is used. Before every key, the tool re-measures the source and refuses if it has degraded. Run it on hardware you control: no statistical test can detect a source that is deterministic but looks random, such as a hypervisor that synthesizes timings.

**How the measured entropy sets the fold.** The tool picks the smallest XOR fold that reaches δ ≤ 2^-64 per conversation, assuming independent raw bits. With `--nist`, the lower of our estimate and NIST's is used. A lower measurement costs speed, not safety, until about 0.508 bits per raw bit; below that, the tool refuses.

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

### 1. Meet once, in person

On the receiver's machine (the receiver is Maxwell's Demon), after `assess`:

```bash
python3 mdemon.py setup --receiver ~/maxwell --sender /media/usb/sender --conversations 1000
```

This takes a few minutes. The receiver keeps `~/maxwell`; the sender takes the `sender` folder home on the USB stick and copies it to their machine, then runs `python3 mdemon.py assess --profile ~/sender` there. 1,000 conversations need 96 kB of pre-shared secret.

### 2. Send a message

The receiver starts waiting:

```bash
python3 mdemon.py receive --profile ~/maxwell --key-out key.bin --envelope-in envelope.bin --out message.txt
```

It writes a one-time public key to `key.bin` (196 kB) and waits up to an hour. Send `key.bin` to the sender over any channel.

The sender seals the message:

```bash
python3 mdemon.py send --profile ~/sender --key key.bin --message-file note.txt --envelope-out envelope.bin
```

Send `envelope.bin` back and place it where the receiver is waiting. The receiver's terminal prints `Delivered`, the message is in `message.txt`, and the one-time key is wiped. A message can be up to 952 bytes; `--message "text"` also works for short notes.

### 3. Check what is left

```bash
python3 mdemon.py status --profile ~/maxwell
```

When the conversations run out, meet again and run `setup` with fresh folders.

## What travels, and what never does

| File | Travels? | Notes |
| --- | --- | --- |
| `key.bin` | yes, over any channel | tagged: a swapped or altered key is detected by the sender |
| `envelope.bin` | yes, over any channel | tagged: a swapped, altered or replayed envelope is rejected |
| `public_A.npy`, `public_A.tag` | once, at the meeting (or later, openly) | tagged: a swapped matrix is refused on every load |
| `psk.bin` | **only in person, once** | whoever has it can impersonate either side |
| `journal.txt` | **never** | it is what stops a conversation number from being reused |
| `calibration.json` | **never** | describes one machine; it is refused anywhere else, so each machine runs `assess` |

## Rules that keep it safe

- **One profile, one machine.** Never run the same profile on two machines, and never restore an old copy of `journal.txt` from a backup: two journals could hand out the same conversation number twice.
- **Never commit or share `psk.bin` or `journal.txt`.** The `.gitignore` already excludes them.
- **If the sender sees "possible man in the middle", stop.** That conversation number is now used up; the receiver simply runs `receive` again for a new one.
- **Keep the profile folder on encrypted storage.** Overwriting files on SSDs does not guarantee the old data is gone.
- **`--message` puts the text in Python strings**, which cannot be wiped. Prefer `--message-file` for anything sensitive.

## Using it as a library

```python
import maxwells_demon as md
psk = md.PreShared("psk.bin", "journal.txt")
A = md.load_public_matrix("public_A.npy", "public_A.tag", psk)
maxwell = md.MaxwellsDemon(A, psk)          # receiver: new_key(j), open(envelope)
sender = md.Sender(A, psk)                  # sender:   seal(key, message)
```

Messages go in and come out as numpy views on locked memory (`securemem.SecureBuffer`); call `.wipe()` when done. See `example.py`.

## Results

| | |
| --- | --- |
| Lattice | n = 768, q = 3329, noise in −2…2 |
| Estimated attack cost (core-SVP, cheaper of primal and dual) | 2^180 classical, 2^163.5 quantum (dual); primal 2^182, 2^165 |
| Security proofs | IND-CPA from decision-LWE with an explicit bound; active attacker reduced to it via one-time tags (textbook, Section 7) |
| Forging a tag | at most 2^-131 per attempt (public matrix), 2^-138 (public key), any computer |
| Decryption failure | at most 2^-62.5 per envelope, and detected |
| Randomness | measured per machine by `mdemon.py assess`; test machine 0.82–0.85 bits per raw bit, about what a perfect coin scores on these estimators; fold 32 gives δ ≤ 2^-73 per conversation; 188/188 NIST SP 800-22 sub-tests |
| Test suites | 21/21 attack checks, 12/12 tag cross-checks, 17/17 assessment checks; 0 copies of secrets found in memory |
| Sizes | public key 196,645 bytes; envelope 7–57 kB; public matrix 1.2 MB |

## Repository

| Path | Contents |
| --- | --- |
| `mdemon.py` | command-line tool: assess, setup, receive, send, status |
| `maxwells_demon.py` | the scheme |
| `securemem.py` | locked, wipeable memory |
| `jitter.py` | physical randomness, health tests, extraction |
| `entropy.py` | per-machine entropy assessment (SP 800-90B estimators) and the gate |
| `example.py` | one conversation on one machine |
| `tests/` | attack suite, tag cross-check, assessment tests, memory scan |
| `tools/` | security estimates, lattice attacks on small instances |
| `experiments/` | critical-line placement, stereographic decoding, running Equation Automata backwards |
| `physics/` | the Equation Automata port and the experiments behind the physics |
| `docs/` | the textbook |
| `index.html` | the project page |

## How to verify

**Lattice attacks, with the community estimator** ([lattice-estimator](https://github.com/malb/lattice-estimator), needs SageMath). Our parameters are exactly its built-in `schemes.Kyber768`, viewed as plain LWE:

```python
# sage -python
from estimator import *
params = LWE.Parameters(n=768, q=3329, Xs=ND.CenteredBinomial(2), Xe=ND.CenteredBinomial(2), m=768)
LWE.estimate.rough(params)   # minutes: primal and dual-hybrid, core-SVP style; compare with tools/params.py
LWE.estimate(params)         # longer: every supported attack
```

Our own script (`python3 tools/params.py`) gives 2^180 classical for the dual attack and 2^182 for the primal. For Kyber-512 parameters it gives a primal estimate of 2^112, where the estimator's rough mode reports 2^118.6, so our model looks conservative. Run it to confirm n = 768.

**Randomness, with NIST's tool** ([SP800-90B_EntropyAssessment](https://github.com/usnistgov/SP800-90B_EntropyAssessment)). Dump raw bits and compare its `H_original` with `entropy.py`:

```bash
python3 -c "import entropy; entropy.raw_lsbs(1_000_000).tofile('lsb.bin')"
ea_non_iid lsb.bin 1
```

## Experiment: can Equation Automata be run backwards?

### Pre-registered test 1: the original rule (not exponential)

Fixed before running, in `experiments/ea_decide.py`: if at least 3 of 4 runs at 10³ (1,000 cells, `equation-3D.py`, p = 6/27, 1 step) are solved within 40 minutes, growth is not exponential. Result: all 4 were solved in 2.0, 6.4, 6.7 and 6.9 min, and all 4 at 9³ in 1.6–5.5 min. **Verdict: not exponential.** The exponential fit had predicted about 3 hours at 10³. A simple patch attack, solving slab by slab with backtracking (`experiments/ea_patch.py`), was no faster: 8³ in 42 s, 9³ in 97 s, 10³ in 557 s. Smaller cube-shaped patches remain untried.

### The Frustrated Ising automaton: competing neighbourhoods tuned up

**What it is.** In an Ising model, frustration means couplings that cannot all be satisfied at once: around a triangle of antiferromagnetic bonds, at least one bond is always unhappy. Equation Automata has no energy function, so this is Ising-inspired rather than an Ising model. But its competing Moore and von Neumann conditions play the same role: a live cell writes 1s and 0s onto its neighbours, and when one cell receives both in the same step, the raster write order decides it. The **Frustrated Ising automaton** is `equation-3D.py` with the von Neumann gate lowered from H = 3 to H = 1 and the Moore threshold set to B = 12, which roughly doubles the number of such conflicted cells.

Frustration here means cells whose next state is decided by write order because they receive both a 0 and a 1 in the same step. It is controlled almost entirely by the von Neumann gate H (`experiments/ea_frustration_conflict.txt`):

| von Neumann gate H | 1 | 2 | 3 (original) | 4–6 |
| --- | --- | --- | --- | --- |
| Cells decided by write order | 23–28% | 16–19% | about 14% | about 13% |

The Moore threshold B barely matters. For H ≥ 3 the density settles at 0.219–0.221 for every B, essentially 6/27.

**Time to run one step backwards, Frustrated Ising (B = 12, H = 1) vs the original (B = 18, H = 3):**

| Lattice | Frustrated | Original |
| --- | --- | --- |
| 4³ (64 cells) | 5, 5, 28 s | 0.4–3.6 s |
| 5³ (125) | 50, 71, 183 s | 4–5 s |
| 6³ (216) | over 10 min (runs so far) | 7 s |
| 7³, 8³ | over 10 min | 9 s, 55 s |
| 9³ | over 10 min | 1.6–5.5 min |
| 10³ (1,000) | see test 2 | 2–7 min |

### Pre-registered test 2: the Frustrated Ising automaton

Fixed before running, in `experiments/ea_frustrated_decide.py`: 10³, four runs, 40-minute limit. At least 3 solved → not exponential; at least 3 timeouts and a small-size curve that fits exponential better → consistent with exponential; anything else → inconclusive. Phase A at 7³–9³ timed out everywhere. So a phase at 4³–6³ was added after seeing the data, and the deadline moved from 16:30 to 17:00; both changes are disclosed in the script.

**Phase B result:** the first 10³ run was still unsolved at 40 minutes. This showed a flaw in the design: with only two solvable sizes (4³ and 5³), both the exponential and a steep polynomial fit (cells^4) predict timeouts at 10³, so phase B could not separate them. The test was stopped and replaced by a sharper one.

### Pre-registered test 3: intermediate sizes (favours polynomial)

Fixed before running, in `experiments/ea_frust_middle.py`. Measure the Frustrated Ising automaton at 150 cells (5×5×6) and 180 cells (5×6×6), where the two models predict clearly different ratios: 3.69 if exponential, 2.06 if polynomial, dividing line 2.76. Result: 150 cells took 189 and 221 s, 180 cells 190, 292 and 317 s. The ratio of the medians is **1.42**. **Verdict: favours polynomial.** The test was stopped at 15:46 with 5 of 8 runs done; flipping the verdict would have needed both missing 150-cell runs to finish in under about 30 s, against over 3 minutes for every run so far.

**Conclusion.** Frustration makes the automaton 10 to 50 times harder to run backwards at the same size, but between 150 and 180 cells its cost grows like a polynomial, not an exponential. One caveat remains: cubes (6³ and up, all over 10 minutes) behave harder than boxes of similar size, which this test could not separate from a size effect.

### Benchmarks: median time to run one step backwards (3D, p = 6/27)

Generated by `experiments/ea_benchmarks.py` from every result file. Unsolved runs count at their time limit, so a median marked ≥ is a lower bound.

| Cells | Lattice | Original: median | unsolved | Frustrated Ising: median | unsolved |
| --- | --- | --- | --- | --- | --- |
| 64 | 4³ | 2 s | 0 of 2 | 5 s | 0 of 3 |
| 125 | 5³ | 4 s | 0 of 2 | 71 s | 0 of 3 |
| 150 | 5×5×6 | – | – | 3.4 min | 0 of 2 |
| 180 | 5×6×6 | – | – | 4.9 min | 0 of 3 |
| 216 | 6³ | 7 s | 0 of 2 | ≥ 10.0 min | 3 of 3 |
| 343 | 7³ | 9 s | 0 of 2 | ≥ 10.0 min | 1 of 1 |
| 512 | 8³ | 55 s | 0 of 1 | ≥ 10.0 min | 1 of 1 |
| 729 | 9³ | 4.8 min | 0 of 4 | ≥ 10.0 min | 1 of 1 |
| 1000 | 10³ | 6.4 min | 1 of 5 | ≥ 40.0 min | 1 of 1 |
| 1728 | 12³ | ≥ 5.0 min | 1 of 1 | – | – |

### 2D at the original size: where frustration takes effect

The original 2D rule (`equation.py`, p = cos²(π/8)) is already highly frustrated: 36–37% of cells are decided by write order at every size. Conflict clusters grow up to about 80 × 80 to 100 × 100 and then stop, at about 18–20 cells (`experiments/ea_2d_conflict.txt`). That matches the author's observation that neighbourhood and drive effects appear at 100 × 100. **A significant jump at 100 × 100.** Running 2 steps backwards took a median of about 5 s at 32 × 32, but **203 s at 100 × 100**: about 40 times longer for about 10 times the cells, and 4 times more than linear growth would give. At 100 × 100, **one of three instances was still unsolved after 10 minutes** (147 s, 203 s, unsolved), the first hard 2D instance seen. The author attributes the jump to **neighbourhood interactions and frustration**, which only take full effect once the lattice is large enough. The cluster data fits this: conflict clusters keep growing up to about 80 × 80 to 100 × 100 and level off there. The growth of the median is still polynomial: an exponential continuation of the small-lattice trend would predict years, not minutes. Whether the hard tail grows at larger sizes is an open question.

### Pre-registered test 4: the fully anisotropic regime, p = sigmoid(1/√2)

At p = sigmoid(1/√2) ≈ 0.670, the 2D rule forms long stripes along the drive axis, and about 45% of cells are decided by write order (37% at cos²(π/8)). Fixed before running, in `experiments/ea_sigmoid_decide.py`: fit polynomial and exponential curves through the medians at 32² and 64², and compare the median at 100² with the geometric mean of their two predictions (353 s).

| Lattice | Runs (2 steps) | Median |
| --- | --- | --- |
| 32² | 7, 7, 8 s | 7 s |
| 64² | 41, 37, 39 s | 39 s |
| 100² | 177 s, 186 s, unsolved after 10 min | 186 s |

**Verdict: polynomial.** The exponential fit had predicted about 18 minutes at 100². More frustration did not make the problem harder at the original size: at 100² both densities have a median near 3 minutes and one hard instance in three.

**The growth exponent rises with lattice size.** In our measurements, the local growth exponent of the attack time increased with lattice size in both density settings tested: from about 1.0–1.2 at small lattices to about 1.6–1.75 between 64² and 100² (cos²(π/8): about 1.05 from 16² to 32², about 1.6 from 32² to 100²; sigmoid(1/√2): about 1.24 from 32² to 64², about 1.75 from 64² to 100²). Each median rests on three runs. Whether this trend continues, and whether it reflects the model rather than solver or hardware effects (larger instances strain memory and caches), is open; repeating the sizes on another machine or with a second solver would separate the two.


### Background and earlier sweeps

**Question.** Is it hard, given the lattice after T steps, to find any starting lattice that leads to it? If so, the automaton would be a candidate one-way function and could carry part of the security (for example in one-time signatures); if not, it cannot. Random constraint problems become hard exactly where their transition turns first-order (Monasson, Zecchina et al., *Nature* 1999), so the first-order points sin²(π/8) and cos²(π/8) were tested alongside β_c.

**Method** (`experiments/ea_inversion.py`). The exact rule, including the raster write order, the threefold z loop and the floating-point threshold (1 − p)·p, is turned into SAT clauses. That encoding is checked against the original code in 2D and 3D. An off-the-shelf solver (CaDiCaL) plays the attacker. Every preimage found is verified by running it forwards. Raw results: `experiments/ea_inversion_*.csv`.

**2D: not one-way.**

| Lattice (T = 2 steps) | 8 × 8 | 16 × 16 | 24 × 24 | 32 × 32 |
| --- | --- | --- | --- | --- |
| Median time to run backwards (14 densities × 3 runs) | 0.06 s | 1.0 s | 1.9 s | 4.7 s |

- **All 168 solved; time grows polynomially** (about cells^1.3). More steps cost more (12 × 12: median 0.03 s at T = 1, 6 s at T = 6), but never escape.
- **Within 10 to 100 steps, every 2D lattice falls into a fixed point or a short cycle** (period 1 to 12). From then on, running it backwards is trivial: step around the cycle to the right phase.
- **The solver nearly always found a different starting lattice** from the original (166 of 168). The map loses a great deal of information.

**3D: harder for the solver, at tiny sizes.** Time to run 2 steps backwards; t/o = no answer within 120–150 s:

| Initial density p | 4 × 4 × 4 | 5 × 5 × 5 | 6 × 6 × 6 |
| --- | --- | --- | --- |
| 0.1464 = sin²(π/8) | 5 s, 5 s | 12 s, 83 s | 119 s |
| 0.2222 = 6/27 | 7 s, 8 s | 34 s, t/o | t/o |
| 0.5 | 53 s, t/o | t/o, t/o | t/o |
| 0.8536 = cos²(π/8) | 9 s, 55 s | t/o, t/o | t/o |

- **Why 3D differs.** The 3D rule lets the previous lattice show through, and the original starts from an empty one. A state on a cycle is therefore not a valid starting point, so the cycle shortcut fails.
- **What it means.** This is suggestive, not evidence of hardness. The sizes are tiny, and many functions that defeat generic solvers fall to attacks that exploit their structure. The next tests would be longer limits, a step-by-step attack that exploits the rule's locality, and counting preimages.

**Higher dimensions** (`experiments/ea_dimensions.py`). The 3D rule is generalised to d dimensions: births above 2·3^(d−1), face counts against 3^(d−2), von Neumann condition h ≥ d, and p = K_d = 4/(9(d−1)) for both density and threshold, as in the 3D code. At d = 3 it reproduces `equation-3D.py` exactly. Time to run backwards, with a 120 s limit:

| Cells | 2D | 3D | 4D |
| --- | --- | --- | --- |
| about 64 (8², 4³, 3⁴), 2 steps | 0.1 s | 14 s | 2.4 s (3⁴ is degenerate: every neighbourhood covers the whole lattice) |
| 256 (16², 6³ = 216, 4⁴), 2 steps | 3.1 s | t/o | t/o (even 1 step: t/o) |

Running forwards stays cheap: 27 ms for 2 steps of 4⁴ in plain Python. So adding dimensions makes the attacker's generic solver fail much sooner while the defender barely notices. This is the asymmetry a one-way function needs, but only against this attack, at these sizes, and with no proof.

**Which knob grows the attacker's cost?** (`experiments/ea_scaling.py`, 3D at p = K₃ unless noted, two runs each):

| Knob | Measurement | Growth |
| --- | --- | --- |
| Lattice size, 1 step | 4³: 0.4–3.6 s · 5³: 4–5 s · 6³: 7 s · 7³: 9 s · 8³: 55 s · 10³ and 12³: not solved in 5 min | slow up to 343 cells, then steep |
| Number of steps, 4³ | 1: 0.4–3.6 s · 2: 7–14 s · 3: 80–227 s · 4: 60–86 s | rises, then saturates: each step loses information, so preimages multiply |
| Dimension, 1 step | 3D 6³ (216 cells): 7 s · 4D 4⁴ (256 cells): 42–229 s · 4D 5⁴ (625 cells): not solved in 10 min | a large factor; 4D at 625 cells beats a 10-minute limit |
| Density, 1 step at 5³ | p = K₃: 4–5 s · p = 0.5: 14–250 s | hardest near 0.5 |

**The defence hypothesis (open).** The defender adds dimensions and lattice size. Running forwards costs cells × 3^d × steps, which stays polynomial and cheap: 27 ms for 2 steps of 4⁴. The claim to test is that the attacker's cost grows exponentially at the same time. The evidence so far is mixed:
- **Dimension:** a large factor (4D is 6 to 30 times slower than 3D at similar size), but still solved in minutes.
- **Lattice size:** in 2D it does not protect: the original's full 100 × 100 falls in 24 s (1 step) and 203 s (2 steps). In 3D, growth is slow up to 7³, then steep: 8³ took 55 s, and 10³ and 12³ beat a 5-minute limit. In 4D, 5⁴ beat a 10-minute limit.
- **Steps:** cost saturates after about 3 steps.

**Status after the pre-registered tests:** the original rule is not exponential, and the Frustrated Ising automaton is much harder but favours polynomial growth. So Equation Automata carries no security in this scheme. Maxwell's Demon rests on LWE and the one-time tags alone. The open challenge and the open problem below remain.

**Open challenge** (`experiments/ea_challenge.json`). Three targets: 3D 5³ at p = 0.5, 3D 6³ at p = K₃ and 4D 4⁴ at p = K₄, each after 2 steps. Their starting lattices came from physical timing noise and were discarded, so nobody holds a shortcut. Any starting lattice that reproduces a target counts; check it with `python3 experiments/ea_challenge.py verify <name> <file>`.

### Open problem: attack Equation Automata at full size with a local patch attack

The runs in the original repositories use side 100: 100² = 10,000 cells in 2D and 100³ = 1,000,000 in 3D. In 4D, side 100 would be 100⁴ = 100,000,000 cells; a lattice with the same 10,000 cells as the 2D runs is 10⁴. **Only the 2D case could be attacked here, and it fell in minutes.**

| Lattice | Cells | SAT variables for 1 step (measured rate) | Status |
| --- | --- | --- | --- |
| 2D 100 × 100 (the original `equation.py`, p = cos²(π/8)) | 10,000 | 1.1 million (1 step), 2.2 million (2 steps) | **attacked here: 1 step in 24 s; 2 steps median 203 s, 1 of 3 unsolved after 10 min** |
| 3D 100³ | 1,000,000 | about 660 million (about 660 per cell) | far beyond an 8 GB machine |
| 4D 10⁴ | 10,000 | about 55 million (about 5,500 per cell) | beyond an 8 GB machine |
| 4D 100⁴ | 100,000,000 | about 5.5 × 10¹¹ | no computer can hold the encoding |

**Why the attack could not be run.**
- **Size:** a generic SAT attack encodes the whole lattice. The variable count grows with cells × 3^d, so the encodings above exceed this machine's 8 GB, and the largest exceed any machine.
- **Solver time:** already at 10³ and 12³ in 3D, one step was not solved within 5 minutes, nor was 4D 5⁴ within 10 minutes.

**Why "too big to encode" is not security.** The rule is local: each cell after one step depends only on cells at most 2 away. A smarter attacker would invert small overlapping patches and stitch them together. That patch attack's cost may grow only in proportion to the number of cells, whatever the dimension. A simple slab-by-slab version was tried on the original 3D rule (`experiments/ea_patch.py`: 8³ in 42 s, 9³ in 97 s, 10³ in 557 s; 12³ not within 9 minutes). It still encodes the whole lattice, so it cannot reach 100³. A truly local patch attack, which encodes only one patch at a time, and any patch attack on the Frustrated Ising rule remain untried. They should be run before anyone calls the full-size targets hard.

**The open question: a truly local patch attack.** After one or two steps, every cell depends only on cells a few places away. So an attacker never needs the whole lattice in memory: encode one small window, solve it, fix the cells that can no longer change, slide the window on, and backtrack when two windows disagree. The memory stays the same at any size, and the time may grow only in proportion to the number of cells. The open question is:

> **Can a truly local patch attack run Equation Automata backwards at full size (3D 100³ and 4D 10⁴; 2D 100² already falls to the plain solver in minutes), for the original rule and the Frustrated Ising rule, at 1 or 2 steps?**

- **If yes:** the automaton is not a one-way function at any size, and the open challenge falls with it. "Yes" means a verified preimage for each target within **24 hours on one machine with 8 GB of memory**, with time growing at most polynomially in cells across at least three lattice sizes.
- **If it fails, or its cost grows exponentially with window size or lattice size:** that would be the first real evidence that frustration, dimension and size protect the automaton.

The slab attack in `experiments/ea_patch.py` is a starting point but not the answer, because it still encodes the whole lattice.

**Suggested setup, so attempts can be compared.** Sweep cube-shaped windows from 4³ to 8³, overlapping their neighbours by **2 × T cells** for T steps: after one step a cell depends on cells up to 2 away, so that overlap is the least that keeps windows consistent. A window much smaller is underdetermined and backtracking explodes; one much larger defeats the point. For each attempt, report the window size, the overlap, the number of backtracks, the time and the peak memory. Attempts, code and timings are welcome as issues or pull requests; the published challenge targets (`experiments/ea_challenge.json`) are the place to start.

**The physics points are not where the hardness is.** In both 2D and 3D, the hardest instances sit near p = 0.5, where the starting lattice carries the most information. sin²(π/8) is among the easiest densities, and β_c is no harder than its neighbours.

**A physics side result.** Transients are shortest at the first-order points and longest near 0.44–0.5, up to 98 steps at 32 × 32 in 2D. In 3D they reach 552 steps, with cycles of up to 1,680 steps at 16³. That is consistent with critical slowing down near β_c.

## Limits

Proofs cover one conversation against an outsider in a game-based model, not an insider or a composable model, and nobody outside has checked them; attack costs come from our own core-SVP script, not the community lattice estimator; the randomness bound (δ ≤ 2^-73 per conversation at the calibrated fold) assumes independent raw bits, and no test can detect a deterministic source that looks random; authentication needs an in-person meeting; every message needs the receiver online to make a fresh key; an attacker can force a key to expire with 8 junk envelopes; every machine must run `assess` (textbook, Section 5.5); Python cannot guarantee constant time or wipe every transient value; keys are large (module lattices would shrink them more than 100-fold).

## Author

Göktuğ İslamoğlu

## Acknowledgements

Code, experiments and documentation were developed with Claude Opus 5.5 (Anthropic), working with the author.

This project was reviewed twice by Mistral AI's assistant Le Chat. Both reviews shaped what is in this repository:

> Mistral AI, Le Chat. *Review of the maxwells-demon repository* (github.com/goektug/maxwells-demon), 4 December 2026. First review: physics framing, randomness, tags, pre-shared secrets. Second review: per-machine randomness guarantees, tag cross-check, lattice-estimator check. Unpublished correspondence with the author.


**Mistral (Le Chat), review of 2026-12-04.** Mistral read the repository and wrote a critique that shaped this release. Its points, and what was done with each:

| Mistral's point | Response |
| --- | --- |
| The physics framing is branding, not security; placing symbols at 45°/135°/225°/315° is 2-bit quantization plus noise | Agreed for the encryption: the symbol placement adds no security, and Maxwell's Demon rests on LWE and the one-time tags. The physics was then tested separately as a possible source of hardness (see *Experiment*): the Frustrated Ising automaton is 10 to 50 times harder to run backwards than the original, and in 2D there is a significant jump at 100 × 100, which the author attributes to neighbourhood interactions and frustration. Growth stays polynomial so far, so whether the physics can carry security is an open problem, not a dismissed one |
| Jitter randomness is hard to justify; an attacker who models it better breaks everything downstream | Agreed; this is the main open risk. New textbook Section 5.5 bounds it under an explicit model and lists what remains |
| Hand-rolled tags have "the same proof problem" | Not quite: the tags are a Wegman–Carter polynomial MAC with one-time keys, which is unconditionally secure. The bound is now written out as a lemma. Its one dependency is good randomness, which leads back to the point above |
| One-time pre-shared secrets are operationally restrictive | Agreed; listed under Limits. A from-scratch lattice signature would remove it |
| Suggested: rigorous entropy analysis; reduction to a stated assumption with concrete parameters; review by cryptographers | The first two are done in this release, as far as a model allows. The third is open, and reviews are welcome |

**Mistral (Le Chat), second review of 2026-12-04.** It re-read the repository and set three priorities, which shaped v3.1:

| Mistral's point | Response |
| --- | --- |
| Per-machine randomness guarantees; a one-shot assessment certifies the benchmark machine, not the user's | `mdemon.py assess` stores a per-machine calibration; every key re-checks the source and refuses below the bar |
| Report the δ bound and the margin against a target, not just pass/fail | The assessment prints δ and the margin for every fold, and warns when the margin is under 3 bits |
| Wire the repetition-count and adaptive-proportion tests to the calibrated cutoffs; say what they cannot catch | Done; `tests/test_assess.py` shows a deterministic fake source passing everything |
| Cross-check the tag arithmetic against an independent implementation, with edge cases and near-miss forgeries | `tests/test_tags.py`, including the exact best forger on a small prime and two planted bugs |
| Put the lattice-estimator command in the README so an outside check is one command away | *How to verify*, above |
| Its first reading of the tags as "self-built MACs" | It agreed that one-time Wegman–Carter tags have a complete information-theoretic bound, so the remaining risk was the arithmetic, now cross-checked |

A post-quantum encryption scheme built from scratch, whose messages sit on the critical points of the 2D Ising model.

The receiver plays Maxwell's Demon. It holds a small secret that lets it sort noisy lattice values back onto four critical points; to everyone else the same values look like noise spread evenly around the circle. Every random number comes from CPU timing jitter, every secret lives in locked memory and is wiped after use, and nothing relies on outside cryptography libraries, hash functions or standards.

> **Status: research prototype.** It passes every test in this repository, but nobody outside its development has reviewed it, and its security proofs (textbook, Section 7) have not been checked by anyone else. Do not protect real data with it.

Full textbook: [`docs/textbook.pdf`](docs/textbook.pdf).

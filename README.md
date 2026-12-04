# Maxwell's Demon

**Website: [goektug.github.io/maxwells-demon](https://goektug.github.io/maxwells-demon/)**

## Changelog

### 2026-12-04: security proofs and a randomness threat model

Prompted by an outside review from Mistral's Le Chat assistant (see *Acknowledgements* below). No change to the scheme or its wire format (still version 3).

- **Proofs (textbook, Section 7).** Theorem 1: confidentiality from decision-LWE, with the explicit bound Adv ≤ 128·ε(n, n) + n_b·ε(n, n + 128) + 2δ. Lemma: the exact forgery bound of the one-time tags, including how their 61-bit keys are read. Theorem 2: an attacker who controls the network gains only the tag-forgery odds on top. Insiders and composable models are listed as open.
- **Dual attack estimated** (`tools/params.py`). It is slightly cheaper than the primal attack, so the estimate drops from 2^182 / 2^165 to **2^180 classical, 2^163.5 quantum**.
- **Randomness threat model (textbook, Section 5.5).** Under independent raw bits, δ ≤ 2^-29.6 per conversation with the current 16-fold XOR, or 2^-78 with a 32-fold XOR. The section covers which attackers the health tests catch and which they don't: a bias down to about 0.68 bits per sample goes unnoticed.
- **Textbook PDF** rebuilt with typeset formulas; the previous export showed raw LaTeX.
- README and website updated to match.

### First public release

The scheme (wire format version 3), command-line tool, attack suite, memory scan, textbook and project page.

## Acknowledgements

**Mistral (Le Chat), review of 2026-12-04.** Mistral read the repository and wrote a critique that shaped this release. Its points, and what was done with each:

| Mistral's point | Response |
| --- | --- |
| The physics framing is branding, not security; placing symbols at 45°/135°/225°/315° is 2-bit quantization plus noise | Agreed. Security rests on LWE alone; the README and textbook say so |
| Jitter randomness is hard to justify; an attacker who models it better breaks everything downstream | Agreed; this is the main open risk. New textbook Section 5.5 bounds it under an explicit model and lists what remains |
| Hand-rolled tags have "the same proof problem" | Not quite: the tags are a Wegman–Carter polynomial MAC with one-time keys, which is unconditionally secure. The bound is now written out as a lemma. Its one dependency is good randomness, which leads back to the point above |
| One-time pre-shared secrets are operationally restrictive | Agreed; listed under Limits. A from-scratch lattice signature would remove it |
| Suggested: rigorous entropy analysis; reduction to a stated assumption with concrete parameters; review by cryptographers | The first two are done in this release, as far as a model allows. The third is open, and reviews are welcome |

A post-quantum encryption scheme built from scratch, whose messages sit on the critical points of the 2D Ising model.

The receiver plays Maxwell's Demon. It holds a small secret that lets it sort noisy lattice values back onto four critical points; to everyone else the same values look like noise spread evenly around the circle. Every random number comes from CPU timing jitter, every secret lives in locked memory and is wiped after use, and nothing relies on outside cryptography libraries, hash functions or standards.

> **Status: research prototype.** It passes every test in this repository, but nobody outside its development has reviewed it, and its security proofs (textbook, Section 7) have not been checked by anyone else. Do not protect real data with it.

Full textbook: [`docs/textbook.pdf`](docs/textbook.pdf).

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

## Try it in one minute

```bash
python3 example.py            # one complete conversation on one machine
python3 tests/test_attacks.py # 21 attack, robustness and memory checks (about 2.5 minutes)
python3 tests/memscan.py      # search the process memory for leftover secrets
```

The first run generates the public matrix from physical noise, which takes about a minute.

## How to use it between two people

The command-line tool `mdemon.py` does everything. Keys and envelopes are ordinary files that you move over any channel: e-mail, chat, a USB stick. Each person keeps a **profile**: a folder holding `psk.bin` (the pre-shared secret), `journal.txt` (which conversations are used up), `public_A.npy` and `public_A.tag`.

### 1. Meet once, in person

On the receiver's machine (the receiver is Maxwell's Demon):

```bash
python3 mdemon.py setup --receiver ~/maxwell --sender /media/usb/sender --conversations 1000
```

This takes a minute or two. The receiver keeps `~/maxwell`; the sender takes the `sender` folder home on the USB stick and copies it to their machine. 1,000 conversations need 96 kB of pre-shared secret.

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
| Randomness (test machine) | 0.834 bits of min-entropy per raw bit (NIST SP 800-90B); 188/188 NIST SP 800-22 sub-tests |
| Test suite | 21 of 21 checks pass; 0 copies of secrets found in memory |
| Sizes | public key 196,645 bytes; envelope 7–57 kB; public matrix 1.2 MB |

## Repository

| Path | Contents |
| --- | --- |
| `mdemon.py` | command-line tool: setup, receive, send, status |
| `maxwells_demon.py` | the scheme |
| `securemem.py` | locked, wipeable memory |
| `jitter.py` | physical randomness, health tests, extraction |
| `example.py` | one conversation on one machine |
| `tests/` | attack suite and memory scan |
| `tools/` | security estimates, lattice attacks on small instances |
| `experiments/` | critical-line placement, stereographic decoding |
| `physics/` | the Equation Automata port and the experiments behind the physics |
| `docs/` | the textbook |
| `index.html` | the project page |

## Limits

Proofs cover one conversation against an outsider in a game-based model, not an insider or a composable model, and nobody outside has checked them; attack costs come from our own core-SVP script, not the community lattice estimator; the randomness bound (δ ≤ 2^-29.6 per conversation) assumes independent raw bits; authentication needs an in-person meeting; every message needs the receiver online to make a fresh key; an attacker can force a key to expire with 8 junk envelopes; randomness must be re-assessed on every machine (textbook, Section 5.5); Python cannot guarantee constant time or wipe every transient value; keys are large (module lattices would shrink them more than 100-fold).

## Author

Göktuğ İslamoğlu

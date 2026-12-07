# Maxwell's Demon

> [!WARNING]
> **Research software.** A post-quantum encryption scheme built from scratch, with written proofs that **no outside cryptographer has checked yet**. Do not use it to protect real secrets. Attacks, reviews and questions are welcome as issues.

Public-key encryption written from scratch in Python: plain **LWE** at Kyber-768's parameters (attack cost 2^180 classical, 2^163.5 quantum), one-time keys, one-time Wegman–Carter tags, and randomness measured from the machine's own timing noise. Each symbol sits on a critical point of the 2D Ising model. Alongside it, an experiment: can the author's cellular automaton make attacks harder still?

**[Website](https://goektug.github.io/maxwells-demon/)** · **[Textbook with the proofs](docs/textbook.pdf)** · **[Full usage guide](docs/USAGE.md)**

---

## Why "Maxwell's Demon"

In 1867 James Clerk Maxwell imagined a tiny being, now known as Maxwell's demon, guarding a door between two chambers of gas. It lets fast molecules through one way and slow ones the other, sorting disorder into order. It seems to break the second law of thermodynamics, but it can only do so because it *knows* something about every molecule.

Here the receiver plays Maxwell's demon. To everyone else, ciphertext values are spread evenly around the circle, pure disorder. The receiver holds the secret key, and with it every value settles onto one of four Ising critical points. The only difference is information.

The paradox was resolved when Landauer and Bennett showed that Maxwell's demon has to erase its memory, and erasing has a cost. Maxwell's Demon, the software, forgets too: after each message it wipes the one-time key, and that key never answers again. And Maxwell's demon guards a door, which is where escalation would stand: letting honest senders through and making attackers pay.

The second law says sorting is never free: someone pays. Escalation is how Maxwell's Demon makes sure it is the attacker. Each added dimension multiplies the states an attacker must search (2^16, 2^64, 2^256, 2^1024 at side 4), while the defender's step stays cheap. A large state space alone is no proof of hardness (2D fell in 37 conflicts), so whether that cost grows exponentially is still being tested.

## Two parts, one repository

| | **Maxwell's Demon** (the encryption) | **Escalation** (the experiment) |
| :--- | :--- | :--- |
| **What it is** | A finished tool: encrypt a message to someone you met once | A research lab: can the author's cellular automaton make attacks exhaust themselves? |
| **Security** | Rests on LWE and the one-time tags alone, with written proofs | **None yet.** It is a measured hypothesis, not part of the encryption |
| **Physics** | Each symbol sits on a 2D Ising critical point | A frustrated Ising automaton whose coupling comes from K_d |
| **Run it** | `mdemon.py` (assess, setup, receive, send) | `experiments/escalation/escalation.py` |

You can use the encryption without ever running the experiment, and the experiment never touches your keys or messages. They meet at one point, so far only on paper: the encryption already **detects attacks** (after 8 rejected envelopes it erases the key). That signal is where escalation would plug in, once the automaton has a proven role. How that could work, and what it would take: **[docs/ESCALATION.md](docs/ESCALATION.md)**.

## The frustrated Ising model

The **Ising model** is a grid of cells, each either up or down. Every cell prefers to agree with its neighbours, and a *coupling* sets how strongly. Below a critical coupling the grid is disordered; above it, order appears.

A model is **frustrated** when not every preference can be satisfied at once, so no arrangement makes every cell happy. In the author's [Equation Automata](https://arxiv.org/abs/2607.23167), the frustration comes from competing neighbourhoods: in a single step, one neighbour can push a cell to up while another pushes it to down, and the order of the writes decides. That conflict is what makes the automaton hard to run backwards.

## K_d: the coupling in any dimension

The exact critical coupling is known only in 2D. The author's approximation gives it for every dimension d:

**K_d = 4 / (9 (d − 1))**

In 3D this gives 2/9 ≈ 0.2222, within 0.3% of the simulated value (≈ 0.2217). It drifts slowly in higher dimensions (5D: 0.111 against ≈ 0.114). The coupling sets the share of live cells p through **p (1 − p) = K_d**, taking the dense root: p = 2/3 in 3D, 0.82 in 4D, 0.87 in 5D. (2D uses p(1 − p) = 1/8, so p = cos²(π/8).) The 2D model converges to the Ising critical inverse temperature, β_c = ½ ln(1 + √2) ≈ 0.4407.

## Escalation

The defender runs the automaton forwards, which is cheap. An attacker has to run it **backwards**: find a lattice that leads to the one they see. The plan: when an attack is detected, the defender rebuilds the automaton in one more dimension, with K_d setting the new coupling. (Detection is designed, not yet built.)

### The puzzle: the other side of the Garden of Eden

A **Garden of Eden** is a lattice with no predecessor: no lattice leads to it, so it can only ever be a starting state (Moore and Myhill, 1962–63). Running the automaton backwards is the constructive side of that question, the **predecessor problem**: given a lattice, find one that leads to it.

- **Every puzzle has an answer.** Many lattices lead to the same one here, and by the Garden of Eden theorem such a rule also has lattices with no predecessor. So a random lattice may be unsolvable. Puzzles are therefore made forwards, from a starting lattice drawn from physical noise and then discarded.
- **Why dimension matters.** In one dimension a predecessor can be found quickly by sweeping along the line (de Bruijn graphs; Sutner, 1991). For some cellular-automaton rules, deciding whether a predecessor exists is NP-complete (Sutner, 1995). Whether this rule's puzzles are hard in practice is the open question that escalation tests.

### Overwhelming Attackers

![The automaton escalating from 2D to 5D: a SAT solver cracks 2D and 3D, while 4D and 5D stay unsolved after 80 million conflicts](docs/escalation.png)

Each added dimension raises the ceiling on what an attack can cost toward fully exponential, while the defender's step stays fast (0.5 ms at 4⁵). A SAT solver against one instance per dimension, side 4:

| Dimension | Cells | Attacker |
| :--- | :--- | :--- |
| 2D | 16 | cracked in 37 conflicts, instantly |
| 3D | 64 | cracked in 138,105 conflicts, 8 seconds |
| 4D | 256 | **unsolved** after 80 M conflicts (run stopped there) |
| 5D | 1,024 | **unsolved** after 80 M conflicts (run stopped there) |

Consistent with exponential attack cost, **not yet proven**: one solver, one instance per size, and unsolved runs give only lower bounds. The automaton carries no security in the encryption itself. Details and limits: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

## How to use it

### Encrypt a message with Maxwell's Demon

Try it on one machine first:

```bash
pip install numpy
python3 example.py                 # one complete encrypted conversation
python3 tests/test_attacks.py      # 21 attack, robustness and memory checks
```

Between two people, the receiver (Maxwell) and the sender:

```bash
# 0. once on each machine: measure its randomness
python3 mdemon.py assess --profile ~/maxwell

# 1. once, together in person: create the shared secret (the sender takes their folder home)
python3 mdemon.py setup --receiver ~/maxwell --sender /media/usb/sender --conversations 1000

# 2. per message: the receiver makes a one-time key and sends key.bin
python3 mdemon.py receive --profile ~/maxwell --key-out key.bin --envelope-in envelope.bin --out message.txt

#    the sender seals the message and sends envelope.bin back; the receiver's command opens it
python3 mdemon.py send --profile ~/sender --key key.bin --message-file note.txt --envelope-out envelope.bin
```

Key and envelope files can travel over any channel. The profile folders never do. Every step, with the safety rules: **[docs/USAGE.md](docs/USAGE.md)**.

### Run the escalation experiment

Needs `pip install python-sat`. It saves every checkpoint and resumes if interrupted:

```bash
python3 experiments/escalation/escalation.py run results
python3 experiments/escalation/escalation.py report results
```

Or use the [Colab notebook](experiments/escalation/Maxwells_Demon_escalation.ipynb).

## Repository

```text
maxwells-demon/
├── maxwells_demon.py   mdemon.py   jitter.py   entropy.py   securemem.py   example.py
├── tests/          attack suite, tag cross-check, assessment tests, memory scan
├── tools/          security estimates, lattice attacks on small instances
├── experiments/    Equation Automata: escalation runner, inversion attacks, pre-registered tests
├── physics/        the Equation Automata port and the physics experiments
└── docs/           textbook, usage, escalation, experiments, randomness, changelog, acknowledgements
```

**Equation Automata:** [2D](https://github.com/goektug/Equation-Automata) · [3D](https://github.com/goektug/Equation-Automata-3D) · [paper](https://arxiv.org/abs/2607.23167)

Göktuğ İslamoğlu. Built with Claude Opus 5.5 (Anthropic), reviewed by Mistral AI's Le Chat ([acknowledgements](docs/ACKNOWLEDGEMENTS.md), [changelog](docs/CHANGELOG.md)).

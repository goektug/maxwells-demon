# Study note: spin-glass proof-of-work and Ising machines (attacker intelligence)

Bucket 4, read 10 December 2026 from abstracts and summaries. The DIMPLE paper itself was not located in this pass; the oscillator Ising machines below are its family and stand in for it until it is found.

- Amin et al. (D-Wave, 2025). Blockchain with proof of quantum work. arXiv:2503.14462. https://arxiv.org/abs/2503.14462
- (2018). Blockchain platform with proof-of-work based on analog Hamiltonian optimisers. arXiv:1802.10091. https://arxiv.org/abs/1802.10091
- Graber, Hofmann (2024). An integrated coupled oscillator network to solve optimization problems. Communications Engineering. https://doi.org/10.1038/s44172-024-00261-w
- Efficient optimization with higher-order Ising machines. Nature Communications. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10533504/
- Chou, Bramhavar, Ghosh, Herzog (2019). Analog coupled oscillator based weighted Ising machine. Scientific Reports. https://doi.org/10.1038/s41598-019-49699-5

## What exists

- **Spin-glass proof-of-work** has been proposed twice: with analog Hamiltonian optimisers (2018), and by D-Wave (2025), where mining needs a quantum annealer and finding low-energy states of a programmable spin glass replaces hashing. It ran across four D-Wave processors. Its aim is the opposite of ours: it wants special hardware to be required.
- **Ising machines** are hardware built to find low-energy states of an Ising model. A 28 nm chip with 1,440 coupled oscillators solves problems in about 950 ns at about 319 µW per node. Higher-order versions map SAT problems directly and beat second-order machines on k-SAT benchmarks.

## What it means for our puzzle and gate

1. **Our puzzle has exactly the form these machines accelerate.** Its predecessor problem can be written as SAT, and so as a (higher-order) Ising problem. An 8 × 8 × 8 box has 512 cells, within the size of existing chips. An attacker with an Ising machine could gain a large constant factor, as GPUs do on hashes.
2. **This sharpens the fairness problem** (gate v1 notes): ranking by effort would favour whoever owns such hardware. The wait budget for the slowest supported device, and the cap, matter more.
3. **It makes the bucket 5 annealing work attacker intelligence, not physics curiosity.** Simulated annealing on the puzzle's Ising form is the software stand-in for these machines. Today's cheap attacks (annealing solved 1 of 15, closest miss growing with size) are the first data point: at these sizes, annealing-type search does worse than the SAT solver. Whether that holds at chip speeds is open.
4. **Not adopted:** a design that requires special hardware (proof of quantum work). Our accessibility rule needs ordinary devices to solve the puzzle.

## Still open

Locate DIMPLE itself; check whether the escalation (dimension raises cost) survives on hardware that solves locally in parallel.

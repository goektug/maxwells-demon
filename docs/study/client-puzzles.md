# Study note: client-puzzle difficulty, one puzzle versus many

Bucket 4, read 10 December 2026, from the abstracts and the authors' summaries (Stebila et al. read in full on 10 Dec; Groza–Warinschi and Canetti–Halevi–Steiner still from abstracts).

- Stebila, Kuppusamy, Rangasamy, Boyd, González Nieto (2011). Stronger difficulty notions for client puzzles and denial-of-service-resistant protocols. CT-RSA 2011, LNCS 6558, 284–301. https://www.douglas.stebila.ca/research/papers/CTRSA-SKRBG11 (ePrint 2010/649)
- Groza, Warinschi. Revisiting difficulty notions for client puzzles and DoS resilience. ISC 2012. https://www.aut.upt.ro/~bgroza/Papers/puz-isc.pdf
- Canetti, Halevi, Steiner (2005). Hardness amplification of weakly verifiable puzzles. TCC 2005. https://www.iacr.org/archive/tcc2005/3378_020/3378_020.pdf

## The point

The earlier definitions (Chen et al. 2009; Stebila and Ustaoglu 2009) only make one puzzle hard. They do not guarantee that n puzzles cost n times as much, and there are puzzles where they don't. A DoS attacker solves many puzzles, so what matters is the cost of many. Stebila et al. define "strong" difficulty, interactive and non-interactive, where n puzzles cost about n times one. Groza and Warinschi separate two further properties: no solver beats the prescribed algorithm, and the relation between solving puzzles one after another and all at once. Canetti, Halevi and Steiner show that many independent instances are harder together when solutions can at least be checked, and give puzzles that can't be checked where many cost no more than one.

## What it means for our puzzle and gate v1

1. **Many puzzles must cost many times one.** Our instances share one rule and one box size. A SAT solver might reuse what it learned on one instance for the next (incremental solving, kept learned clauses). That would be exactly the amortisation these papers warn about.
2. **A concrete test (proposed for bucket 4 or 5):** solve n instances of one box size with one incremental solver that keeps its learned clauses, against n fresh solves; report the ratio. Fresh, independent starting states per seed are the design response if the ratio falls well below n.
3. **"The prescribed algorithm" is not yet defined for us.** Groza and Warinschi's first property asks that nobody beat the intended solver. We don't have an intended solver with a known cost: test 11 measures two SAT solvers, which is evidence, not a bound (tenet 9). Gate v1 can only claim difficulty relative to the best attack measured.
4. **Our solutions are cheap to check** (one forward step of the automaton), so we are in the case where many independent puzzles do get harder together, if the instances really are independent.

## Stebila et al. 2011, read in full (10 Dec, revised full version from the author's site, through a fetch tool's account of the PDF)

- **The amortisation attacks.** Chen et al.'s generic construction: one puzzle costs about 2^k, but once the secret is found, n puzzles cost 2^k + n. A MicroMint-style collision puzzle: n collisions cost about √n·2^(ℓ/2), not n·2^(ℓ/2). Puzzles with a trapdoor (Karame–Capkun with a 500-bit modulus; signature forgery) are cheaper in bulk by factoring once.
- **Strong difficulty.** The attacker may request puzzles and solutions and check answers; it wins by producing n fresh valid solutions. Its success bound for n puzzles in time t must match one puzzle in time t/n, up to a negligible term (an earlier stricter condition was shown unsatisfiable by Groza and Warinschi and replaced). Interactive: the puzzles must come from the server; non-interactive: the client may make them.
- **Proven examples, random-oracle model:** the hash-inversion puzzle (bound ((q + n)/(n·2^d))^n) and Hashcash ((q + n)/(n·2^d)).
- **DoS-resistant protocol D(P):** client nonce and fresh server nonce go into the puzzle string; the server MACs the puzzle so it keeps no state; after a valid solution it stores the transcript to stop replay; no expensive operation before acceptance; the puzzle may have no long-term secret.
- **Limits stated:** random-oracle proofs are heuristic; strong difficulty cannot be proven for a puzzle family in which even a small fraction of instances (their example: 1%) is trivially solvable, because the attacker picks the easy ones.

## What changes for us

1. **Gate v1 must be interactive:** the server chooses each instance (fresh server nonce in the puzzle string, MAC over the puzzle, transcript stored after acceptance), so attackers cannot shop for easy instances.
2. **Easy instances are a real risk for our puzzle.** Today's data already shows a wide spread: at 4³ one target took 34,791 conflicts and another 577,308 with the same solver. The fraction of near-trivial instances per box size must be measured (test 11's data gives the distribution) and either bounded or filtered at generation.
3. **No trapdoor.** Our instances come from a random hidden start with no long-term secret, which fits D(P)'s requirement.
4. **Our puzzle has no random-oracle-style proof**, so any difficulty claim stays empirical (tenet 9).

## The other three, read in full (10 Dec, through a fetch tool's account of each PDF)

- **Groza and Warinschi.** Optimal: nobody beats the puzzle's own solver beyond a negligible term. Difficulty-preserving: optimal, and n puzzles take n times as long on average. Ideal: average solving time close to the maximum. HashTrail and HashInversion are proven both, in the random-oracle model. DoS: earlier definitions allow solving puzzles in advance and spending them later ("next day attack"), so puzzles need lifetimes; a server is protected only while attacker power stays below client power times the inverse of the service time.
- **Canetti, Halevi and Steiner.** For puzzles only the generator can check (weakly verifiable), if one is solved with probability at most ε, n are solved with probability about εⁿ. Their counterexample (commitment puzzles that answer each other) shows n puzzles can be no harder than one when puzzles can be reused as answers. Not about DoS directly.
- **Equihash (Biryukov and Khovratovich).** Find 2^k values whose XOR is zero (generalized birthday); Wagner's algorithm takes about 2^(n/(k+1)) time and memory; cutting memory raises the cost steeply (about q^(k/2) for the algorithm-bound version); about two solutions per input, which blocks amortisation. Example: n = 144, k = 5, about 700 MB and 15 s per solution, 120-byte proof. Their list for a good puzzle: progress-free, memory dominates hardware cost, instant verification, steep time-memory trade-off, tunable, limited parallelism, no amortisation.

## For gate v1, added

1. **Puzzle lifetimes** (Groza–Warinschi's next-day attack): already planned as 30-second single-use challenges; it is now a requirement.
2. **Capacity rule:** the gate holds only while attacker power is below client power times inverse service time. With Ising hardware on the attacker's side this is the number to estimate.
3. **Instances must not answer each other** (Canetti–Halevi–Steiner): each instance bound to its own server nonce, so one solution never fits another puzzle.
4. **Equihash's checklist is the scorecard** for our puzzle; today it fails "tunable" (steps by box size) and is untested on parallelism and hardware.

# Study note: Tor's onion-service proof-of-work

Bucket 4, read 10 December 2026. Sources: Tor proposal 327 (https://spec.torproject.org/proposals/327-pow-over-intro.html) and the hs-pow spec's common protocol (https://spec.torproject.org/hspow-spec/common-protocol.html) and v1 scheme (https://spec.torproject.org/hspow-spec/v1-equix.html). Notes in our own words; numbers as the spec gives them.

## What Tor does

- **Dormant until needed.** The service's suggested effort starts at 0, so honest clients do no work while there is no attack.
- **Load sets the difficulty.** Every 5 minutes the service looks at the last period: total effort of queued requests, requests actually served, whether a backlog built up (more than about a quarter second of work), and the highest effort it had to throw away.
  - Raise if it discarded work above the current suggestion, or a backlog formed and still holds work at or above it. The new value is at least one more, or the average effort per served request if that is higher.
  - Lower to two thirds if there was no backlog.
  - Otherwise keep it.
  - The suggestion is advice: proofs above or below it are still accepted.
- **A priority queue, never a lockout.** Requests are served highest effort first, oldest first among equals. A request with no proof counts as effort 0 and is still queued; only a failed proof is rejected. When the queue grows past its limit (dequeue rate times timeout), the lower-effort half is dropped.
- **Replay.** A (seed, nonce) pair is accepted once while its seed is active: a hash table, or a Bloom filter if false drops are acceptable (clients retry).
- **Clients escalate on retry.** Double the effort below 1,000, then times 1.5; at least 8 on a retry; capped at 10,000. Failures are counted per introduction point.
- **The puzzle itself** is Equi-X (tevador), an asymmetric puzzle: expensive to solve, cheap to verify. Effort is adjusted linearly through a Blake2b condition on the solution. Equi-X has no formal spec; Tor cross-tests two implementations and fuzzes them.

## What it means for our puzzle gate v1

1. **Copy the shape, not the puzzle.** Dormant at 0, effort from measured load, a priority queue, a cap, and the lower half dropped when full. This fits the accessibility rule: nobody is locked out, the device does the work, difficulty is capped.
2. **Verification must be far cheaper than solving.** Tor's main residual attack is flooding with bogus requests that cost the service time to check. Our forward automaton check is cheap, but the junk-envelope cost (27 to 333 ms per tag check in Python) shows our verifier must sit before the tag check and cost microseconds.
3. **Our puzzle's difficulty is not yet tunable linearly.** Tor gets fine, linear steps from a hash condition. Our escalating automaton steps by box size, and test 11 has to show how cost grows before effort can be set from load. A hash-condition layer on top of our puzzle is one way to get linear steps; that would be our own construction and needs its own test.
4. **Replay needs a seed.** Puzzles must be bound to a rotating, service-chosen seed and remembered per seed, or one solution could be replayed.
5. **Test against distributed attackers (tenet 8).** Tor's analysis assumes an attacker can outpay the service at any single moment; the queue only makes honest effort count. Our measurement must include many attacking machines, not one.

## Still to read in bucket 4

The client-puzzle papers (including that n puzzles are not n times harder), Equi-X's design notes, Anubis, CrowdSec, OWASP CRS, mCaptcha, ThreatDefence's rules, Anthropic honeytokens, spin-glass proof-of-work and DIMPLE, and REA.

## Equi-X, the puzzle under Tor's scheme (read 10 Dec, from the README and Tor's spec)

Sources: https://github.com/tevador/equix ; Tor devlog https://tpo.pages.torproject.net/core/doc/tor/md_ext_equix_devlog.html ; Equihash, Biryukov and Khovratovich, https://eprint.iacr.org/2015/946

- A solution is eight 16-bit indices whose HashX values add to 0 mod 2^60: a subset-sum puzzle solved with Wagner's algorithm (Equihash with n = 60, k = 3, with addition in place of XOR). Each nonce has about 2 solutions.
- Verification about 50 µs; about 2,400 solutions per second on one CPU thread; 1.8 MiB of memory; 16-byte solutions.
- GPU resistance comes from two design choices: a new hash function is generated for every attempt (HashX), and the sorting fits in CPU cache, so CPUs keep pace with GPU memory bandwidth. ASIC resistance is not required, because a service can swap its puzzle far faster than a cryptocurrency can.
- The devlog names fast verification as the most important requirement: otherwise an attacker floods the service with invalid proofs.

For our gate: Equi-X is the benchmark our puzzle has to stand next to. Verifying ours is one forward step, also microseconds. Equi-X's hardware argument is designed and tested; ours is untested (bucket 5 GPU item). Swapping the puzzle quickly is a property to keep: gate v1 should name its puzzle by version so it can be replaced.

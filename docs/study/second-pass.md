# Bucket 4, second pass (10 December 2026): source code and the missing links

## Anubis source (github.com/TecharoHQ/anubis, shallow clone, read, not run)

- `lib/challenge/proofofwork/proofofwork.go`: Validate hashes challenge ‖ nonce with SHA-256, hex-encodes it, and accepts if it starts with `Difficulty` zero characters. Difficulty counts hex digits, so each step multiplies the work by 16: no fine steps in between.
- `lib/anubis.go`: a challenge is 64 bytes from crypto/rand, stored with its issue time for 30 minutes, marked spent once used; one retry is granted only for a live, unspent challenge.
- Lesson: single-use, server-random, short-lived challenges (copy); coarse ×16 difficulty steps (avoid: our effort steps must be finer).

## mCaptcha source (github.com/mCaptcha/mcaptcha and pow_sha256)

- `pow_sha256/src/lib.rs`: the target is `u128::MAX − u128::MAX / difficulty_factor`, so the expected work grows linearly with the factor (a factor of 50,000 means about 50,000 hashes), salted per installation. Finer than Anubis.
- Difficulty comes in levels: each level pairs a visitor threshold with a difficulty factor, counted over a configurable duration. Load raises the level; this is mCaptcha's load control.
- Lesson: linear difficulty and load levels are the shape gate v1 wants; our escalating puzzle steps by box size, so a linear layer on top is needed (see tor-pow.md).

## DIMPLE

A webpage, as the author said: "Digital Ising Machines with Programmable Logic, Easily!", an FPGA design by Zach Belateche implementing an oscillator-based Ising machine in digital logic; analysis by Thomas Pluck: https://thomaspluck.github.io/dimple_kuramoto.html . Relevance: cheap FPGA hardware can run oscillator Ising machines, which strengthens ising-hardware.md point 1 (an attacker need not own a custom chip).

## ThreatDefence (github.com/ThreatDefence/agentic-attack-detections, MIT)

- Detections for AI agent attack frameworks: framework folders (Strix among about 60), shared behaviours, WAF rules (Cloudflare, AWS, Azure), decoys, IOC feeds, generated queries for Sentinel, Elastic, Defender and CloudWatch.
- `frameworks/strix/`: Sigma, Suricata, YARA and Zeek rules plus source-code signals and a hunting order. Use: when Strix runs on the laptop, check whether these rules would have seen it (the planned cross-test).
- `decoys/` (decoy.py, build.py): a decoy builder, to compare with our honeytoken plan before writing our own.
- `waf/cloudflare/expressions.md`: the Cloudflare rules for PetRank's log-only step.

## Paper links (client-puzzle note)

- Stebila et al., CT-RSA 2011: https://www.douglas.stebila.ca/files/research/papers/CTRSA-SKRBG11-full.pdf (ePrint 2010/649)
- Groza and Warinschi: https://www.aut.upt.ro/~bgroza/Papers/puz-isc.pdf
- Canetti, Halevi, Steiner, TCC 2005: https://www.iacr.org/archive/tcc2005/3378_020/3378_020.pdf
- Equihash, Biryukov and Khovratovich: https://eprint.iacr.org/2015/946
- Proof of quantum work: https://arxiv.org/abs/2503.14462

Full texts of these papers are still to be read.

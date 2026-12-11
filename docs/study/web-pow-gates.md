# Study note: web proof-of-work gates (Anubis, mCaptcha)

Bucket 4, read 10 December 2026 from project pages, docs and press (source code not yet read; that is the next step, with licences checked first).

- Anubis (TecharoHQ, Go, open source): https://github.com/TecharoHQ/anubis ; LWN overview https://lwn.net/SubscriberLink/1028558/6640bdca9c856920/
- mCaptcha (Aravinth Manivannan, AGPL): https://github.com/mCaptcha/mcaptcha ; CACM article "mCaptcha: Replacing Captchas with Rate Limiters to Improve Security and Accessibility"; mCaptcha net https://mcaptcha.org/blog/introducing-mcaptcha-net ; W3C APA note on proof-of-work techniques https://w3c.github.io/apa/captcha/#proof-of-work-techniques

## What they do

**Anubis.** A reverse proxy in front of a site. The browser must solve a SHA-256 proof-of-work before the request passes. It has fast and slow algorithms, an adjustable difficulty, and rules that weigh a request (for example, a user agent containing "bot") to raise its difficulty. Since 1.20.0 a non-JavaScript "metarefresh" challenge exists beside the JavaScript one. It classifies nothing by behaviour: its protection is economic. Its own author notes that SHA-256 is easy to accelerate, so a determined scraper with hardware gets through; critics add that coarse difficulty steps (leading zero bits) only allow powers of two.

**mCaptcha.** Proof-of-work as a rate limiter, with no image, audio or click. Difficulty varies with load: no delay under moderate load, up to about 2 s under attack. The server verifies with one hash what took the client tens of thousands. Each challenge lives 30 s and can be used once, which stops replay. No IP or session tracking. Rated fully accessible because nothing is interactive, with the caveat that slow devices wait longer. mCaptcha net shares anonymous timing statistics (time, difficulty, worker type) so installations can tune difficulty to real devices; very high difficulty is called out as an accessibility risk.

## What it means for our gate v1

1. **Both confirm the accessibility rule.** Nothing to see, hear or click; the device does the work. mCaptcha is the closest existing design to ours: load-dependent difficulty, short-lived single-use challenges, no tracking.
2. **Fairness for slow devices is the open problem in all of them.** mCaptcha's answer is measuring real devices and keeping the worst-case wait near 2 s. Gate v1 can adopt a wait budget: under attack, the slowest supported device must finish within a stated time.
3. **Hash puzzles are easy to accelerate.** That is the weakness both share and Tor answers with Equi-X. If our automaton puzzle gains little on GPUs and custom hardware, that is its real advantage here, which makes the bucket 5 GPU-resistance item directly relevant.
4. **Short-lived, single-use, seed-bound challenges** (30 s in mCaptcha) are the replay rule to copy.
5. **Cheap verification** is common to all three designs (one hash, or one forward step for us).
6. **Not adopted:** Anubis's user-agent weighting. It is behaviour-based classification, which the accessibility rule and our rejected list exclude.

## Still to read in bucket 4

Equi-X design notes, CrowdSec, OWASP CRS, ThreatDefence's rules, Anthropic honeytokens, spin-glass proof-of-work and DIMPLE, REA; the source code of Anubis and mCaptcha.

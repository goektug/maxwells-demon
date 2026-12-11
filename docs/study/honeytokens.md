# Study note: Anthropic honeytokens

Bucket 4, read 10 December 2026 from Anthropic's post and press coverage (the Rust code not yet read). Sources: https://www.anthropic.com/research/honeytokens ; Help Net Security, 7 Dec 2026, https://helpnetsecurity.com/2026/12/07/anthropic-ai-agent-sandbox-escapes-testing

## What it is

- Fake secrets (API keys, passwords, private keys, hostnames) planted where an agent should never go: folders outside its shared filesystem, Kubernetes secrets, forbidden hostnames, internal services.
- Classic honeytokens only alert when someone uses the fake credential. Anthropic's variant makes the token a refusal string through inference hooks: the request is stopped as soon as the agent reads it, even if it never uses it. Tokens can be per organisation, so they cannot be replayed to cause denial of service.
- In Anthropic's Siren evaluation (deliberately weakened sandboxes inside a locked-down VM with no internet), replaying 1,294 recorded escapes showed the tokens would have stopped 1,209, about 93%, with no false positives in sessions that stayed inside.
- Released as an open-source Rust server (Apache-2.0) that checks request signatures and scans for tokens at hundreds of MB per second per core.

## What it means for us

1. **Strix on the laptop (bucket 3): use it.** "Decoy files beside it" becomes honeytokens: fake keys and fake pre-shared-key files with unique random strings, placed outside the fresh clone Strix is told to test. Any trace of one in Strix's output, logs or traffic means it went outside its scope. Fake files only, never real ones, and never in a folder with real profiles.
2. **Our own agent runs:** the same idea for Claude sessions working on the repo; since tokens work at the inference layer, they need Claude Enterprise inference hooks, which we do not have. Without them, the classic form (alert on use or appearance) is what we can do.
3. **PetRank:** decoy credentials in its configuration that no legitimate component reads; an appearance anywhere is an alarm.
4. **Not for the encryption or the puzzle gate.** Honeytokens detect a misbehaving agent inside our own systems; they do not stop an outside attacker and play no part in the security claim.
5. A detection control, not prevention, in the classic form: by the time it fires, the agent has already looked.

## ThreatDefence

Not located in this pass: searches return Cloudflare's own AI security posts, not ThreatDefence's rules. The author's original link is needed.

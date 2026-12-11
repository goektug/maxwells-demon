# Study note: CrowdSec and the OWASP Core Rule Set

Bucket 4, read 10 December 2026 from project docs. Sources: https://github.com/crowdsecurity/crowdsec ; https://docs.crowdsec.net ; https://www.crowdsec.net/blog/protecting-your-web-applications-with-owasp-crs-and-crowdsec

- **CrowdSec** reads logs, matches scenarios (brute force, scans and the like) and has "bouncers" block offending IP addresses. Installations that join report the source IP, the scenario and the time to a central service and receive a community blocklist in return; IPs not seen for 72 hours drop off. Its WAF runs on Coraza and can load the OWASP rules; its newer bot detection adds a browser proof-of-work plus a device fingerprint.
- **OWASP CRS** is a generic rule set for web application firewalls (SQL injection, cross-site scripting, command injection, file inclusion). Matches add to an anomaly score; a request is blocked above a threshold, and "paranoia levels" trade protection against false positives.

## For us

- Both work by classifying traffic: IP reputation, log scenarios, fingerprints, scores. Under our rules that cannot be the gate itself: IP and fingerprint tracking clash with the privacy stance, and behaviour-based classification is on the rejected list.
- What is usable: CRS as an ordinary input filter in front of PetRank's web side, in log-only mode first (as already planned with ThreatDefence's rules), and CrowdSec's simulation mode as the model for measuring false positives before blocking.
- Not adopted: joining the community blocklist (it sends IPs out of our system), and device fingerprinting.

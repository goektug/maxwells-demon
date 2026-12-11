# Study note: REA (Reverse Engineer Anything)

Bucket 4, read 10 December 2026 from the project page, https://github.com/morluto/rea (official sources: morluto/rea, rea.tools, the rea-agents npm package).

- An MCP server and command line tool that lets an AI agent inspect software, from app behaviour down to native binaries. Inputs: native binaries, JavaScript and Electron apps, .NET assemblies, websites, Android apps, firmware, recorded runtime and network activity. Outputs: pseudocode and assembly for native code; recovered modules and imports for JavaScript; each with evidence and stated limits.
- Needs Node.js and an MCP-capable agent. Native analysis needs an installed engine: Ghidra (free) is the one for us; Hopper, IDA and JEB are commercial. Static JavaScript and .NET inspection need no engine.
- Analysis runs locally, but the agent's model provider sees what the agent sends.
- MIT licence for REA's own code. Its terms: lawful research and software you own or may examine; no cracked tools, stolen keys or licence bypasses; run setup from a trusted folder outside the project being analysed.

## For us

1. **Where it applies.** Our bucket 4 rule already says: read the source first, REA only for compiled or bundled parts. Of what we study, that means the built WebAssembly and minified JavaScript of Anubis and mCaptcha, and compiled Equi-X builds. Everything else is open source and read as source.
2. **Engine:** Ghidra only (free, open source). No commercial engines, no first-run installs we did not choose.
3. **Model:** the no-API-keys rule applies. REA needs an agent; on the author's side that means Claude Code on the subscription, or a local model through Ollama. Code we analyse is open source, so sending it to the agent raises no privacy issue; our own secrets never go near it.
4. **Boundary (bucket 4 rule):** only software we may examine; never against other people's services, never to build a bypass.

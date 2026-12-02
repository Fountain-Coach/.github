# Fountain Coach — Organization source and FCIS architecture

This repository is the **canonical Git owner of Fountain Coach's organization-wide instruction contracts, agent Skills and FCIS architecture**. It is not a running FCIS server and does not publish the public Governance or Fountain Coach websites.

**Proprietary platform · Published interfaces · Independent instruments.** [Rights notice](NOTICE.md) · [Instrument development licence](FCIS-INSTRUMENT-DEVELOPMENT-LICENSE.md). Public readability is not a blanket open-source licence.

## Start here

**[FCIS — The Fountain Coach Instrument System](FCIS-PLATFORM.md)** is the owner-directed canonical platform definition. Copy. Discover. Play. Read it first for the intended application and instrument experience; the technical contracts below continue to own exact implementation and protocol behavior. The native ChatGPT iPadOS app is the reference host and mandatory end-to-end acceptance surface (platformTarget.acceptance.referenceHost).

| Authority | Canonical source | What it owns |
| --- | --- | --- |
| **FCIS instrument template and manifest** | [Schema](FCIS-INSTRUMENT.schema.json) · [Template](FCIS-INSTRUMENT.template.json) | Target package format; the installation and platform acceptance contract is the platformTarget section of FCIS-SYSTEM.json. The template is not an installable package. [Runnable reference](examples/fcis-instrument/) and the platformTarget.protocol section of FCIS-SYSTEM.json define the exact target interfaces. |
| **FCIS whole-system specification** | [FCIS-SYSTEM.json](FCIS-SYSTEM.json) · [validation schema](FCIS-SYSTEM.schema.json) | Prerequisite-free FCIS composition: bootstrap, Go Store/vault, owner/customer, OAuth/MCP, Host/MIDI2, Skills/scenarios, frontend, generation coverage and deployment profiles |
| **FCIS standalone Go stack** | [FCIS-STACK.md](FCIS-STACK.md) | Architecture companion and security invariants; fresh-install independence and optional existing-instance adoption |
| **FCIS canonical HTTP OpenAPI** | [FCIS-OPENAPI.json](FCIS-OPENAPI.json) | Peer normative HTTP operations and wire schemas for the standalone Go target; all implementation/production statuses separately verified |
| **FCIS RFC 0001** | [Organization profile](profile/README.md) | The four independent layers: AGENTS, PLANS, Skills and MCP |
| **Behavioral law** | [AGENTS.md](AGENTS.md) | Organization agent invariants and instruction routing |
| **Active intents** | [PLANS.md](PLANS.md) | Source task history, actual state, evidence and next actions |
| **Goal Fidelity** | [Founding rule](docs/FCIS-Non-Invention-and-Goal-Fidelity.md) | Do not invent requirements or move an owner-controlled DoD |
| **Capabilities** | [FCIS-KIT standard](docs/FCIS-KIT-Standard.md) | Owned instrument contracts, mechanical constraints, release and proof |
| **External providers** | [Official OpenAPI policy](docs/FCIS-Official-OpenAPI-Dependency.md) | Source-pinned provider adapters, tests and example provenance |
| **FCIS-GO canonical Skill** | [`skills/canonical/fcis-go/`](skills/canonical/fcis-go/) | One owner-authored instruction source; its OpenAI plugin copy is a checked projection |
| **Historical maintained Skills** | [`.codex/skills/`](.codex/skills/) | Nine checksum-pinned legacy source procedures in maintenance, not published in FCIS-GO |

### Native application branding

[Brand assets, Apple icon checks and quick rebranding](branding/README.md) — the reusable native presentation reference. Preserve installation identity and scoped operational authority during ordinary branding updates.

### SDK reading desk — humans and agents

Start here before developing an FCIS host integration or embedded instrument. These are upstream reading and discovery sources, not another FCIS specification.

| Need | Official source |
| --- | --- |
| Understand MCP tools, resources, authorization and transport | [MCP specification](https://modelcontextprotocol.io/specification/latest) |
| Build an embedded instrument UI | [MCP Apps quickstart](https://apps.extensions.modelcontextprotocol.io/api/documents/quickstart.html) · [API reference](https://apps.extensions.modelcontextprotocol.io/api/) |
| Read the exact MCP Apps protocol | [Specification and SDK source](https://github.com/modelcontextprotocol/ext-apps) · [MCP Apps specification (2026-01-26)](https://github.com/modelcontextprotocol/ext-apps/blob/main/specification/2026-01-26/apps.mdx) |
| Understand the ChatGPT host | [OpenAI Apps SDK](https://developers.openai.com/apps-sdk) · [MCP server](https://developers.openai.com/plugins/build/mcp-server) · [Interactive UI](https://developers.openai.com/plugins/build/chatgpt-ui) · [Reference](https://developers.openai.com/plugins/reference) · [UI guidelines](https://developers.openai.com/plugins/concepts/ui-guidelines) |
| Study working upstream examples | [OpenAI Apps SDK examples](https://github.com/openai/openai-apps-sdk-examples) · [MCP Apps examples and source](https://github.com/modelcontextprotocol/ext-apps) |
| Read with a reasoning agent | [OpenAI documentation index (llms.txt)](https://developers.openai.com/llms.txt) · [MCP documentation index (llms.txt)](https://modelcontextprotocol.io/llms.txt) |

**FCIS starting convention.** Read the relevant official source, then the [FCIS Platform §§6–7, 14, 17–19](FCIS-PLATFORM.md) and the existing [machine contract](FCIS-SYSTEM.json) (`platformTarget.mcp`, `platformTarget.protocol`, `platformTarget.expression`). Determine whether the intention needs an instrument result, ordinary host expression, or an instrument-owned interactive performance. Prefer compact typed results and the host's own conversational presentation; use the existing embedded MCP Apps surface when the performance itself is interactive or expressive. Preserve one external `fcis.connect` gateway, native MIDI 2.0, existing authorization and FountainStore custody. No additional presenter, native app or provider registration is implied.

**For machines:** follow the same links directly; retrieve the relevant upstream documentation or source file instead of relying on remembered API names. The documentation indexes are discovery aids; use the actual page or source as the authority. If a link is unavailable, resolve the equivalent page through the official SDK entry point. Before implementing, identify the installed SDK/protocol version in the owning source's dependency locks, cite the matching upstream revision or release, and follow the [official dependency policy](docs/FCIS-Official-OpenAPI-Dependency.md). Current documentation, SDK examples and host capability advertisements are not proof that a feature works in the deployed ChatGPT iPadOS sandbox. Check the actual supported host capabilities and preserve fallback. Never copy upstream docs into an independent FCIS authority.

### Provider adapters remain replaceable

OpenAI is an admitted, derived FCIS-GO instruction adapter; its existing
marketplace plugin ID is retained. The owner source for the active procedure
is now `skills/canonical/fcis-go/SKILL.md`. The OpenAI-specific
`.codex/skills/fcis-go/` and installed Git-backed plugin must match its
content by pinned SHA-256; see
[`skills/provider_projection.py`](skills/provider_projection.py).
Anthropic is another potential adapter, **not yet admitted or validated**.
No vendor may become the authority for FCIS instructions, execution grants,
customer knowledge or persistent state. The nine historical `.codex` source
procedures are preserved under source maintenance for a separate reviewed
compatibility migration.

### Business priority P0 — Fountain Coach independence (24 November 2026)

**Business independence precedes marketplace growth.** Fountain Coach owns the
authoritative identity, customer knowledge, capability policy, durable execution
evidence and recovery path. ChatGPT/OpenAI, GitHub hosting, model subscriptions,
marketplace plugin management and other external delivery channels are optional
integrations, not mandatory runtime/owner-administration dependencies. Continue
using the existing GitHub source authority and optional adapters; no new
repository, issuer, Skill, plugin or payment requirement is implied.

The **next acceptance** is one independently operable owner journey through the
already specified Fountain Coach standalone Go/Access/Store/Host boundaries:
owner sign-in, effective capability/grant inspection, one permitted deterministic
operation and persistent receipt, one denied/revoked call, and a verified state
recovery while ChatGPT is absent. Source tests and current deployed partial
capabilities do not by themselves prove the complete journey.
[Active owner decision](PLANS.md) · [Provider boundary](docs/FCIS-Model-Provider-Boundary.md).

### Current architecture priorities

**First:** Prerequisite-free standalone Go FCIS as defined in [FCIS-SYSTEM.json](FCIS-SYSTEM.json): zero prior FCIS state, private native Store/vault, single-use first-owner WebAuthn claim, OAuth/MCP, bundled Access UX, software Host and optional admitted machine/MIDI2 instruments. **Separately**, the existing `fcis.fountain.coach` installation may be adopted with identity, grants and custody preserved; this is not a first-install prerequisite.

**Second:** A separately admitted provider-neutral payment instrument with **Stripe as the first adapter**. Payment integration does not block FCIS Go cutover.

These are **architecture decisions**, not claims that the new Go service or payment instrument has been released. For authoritative whole-system scope and source coverage, read [FCIS-SYSTEM.json](FCIS-SYSTEM.json), then [FCIS-STACK.md](FCIS-STACK.md) and the peer [FCIS-OPENAPI.json](FCIS-OPENAPI.json). The JSON specification has passed **source-only** validation on protected GitHub review; it is not a generated binary, Go runtime test, operator grant or production release.

## Source-owning and consuming repositories

The stack specification [maps each source boundary](FCIS-STACK.md#10-source-ownership-and-top-down-navigation) without copying the specification into domain repositories. Primary source owners include [midi2-gpu-fabric](https://github.com/Fountain-Coach/midi2-gpu-fabric), [Fountain-Store](https://github.com/Fountain-Coach/Fountain-Store), [midi-backplane](https://github.com/Fountain-Coach/midi-backplane), [midi2](https://github.com/Fountain-Coach/midi2), [FountainAuthKit](https://github.com/Fountain-Coach/FountainAuthKit) and the enrolled-Host contracts. Consumer and publication boundaries remain owned by [Reframe](https://github.com/Fountain-Coach/Reframe), [Fountain Press](https://github.com/Fountain-Coach/fountain-press), [Fountain Coach public site](https://github.com/Fountain-Coach/fountain.coach) and [public Governance](https://github.com/Fountain-Coach/governance.fountain.coach).

## Maintenance contract

1. Change the architecture **only** in the canonical [FCIS-STACK.md](FCIS-STACK.md) through a reviewed Git PR. The RFC, security standards and domain protocol owners retain their separate normative authority.
2. When that change affects an actual interface or consuming obligation, update the affected source-owning repository's contract and its short README backlink. Never copy a second normative architecture into downstream README files.
3. Verify canonical links and the repository's required checks. Git source admission, installed plugins, admitted capabilities, published sites and live production must be accepted separately.
4. Keep **priority two** external payment work distinct from the already accepted **priority one** Go cutover DoD.

The organization's [canonical FCIS Skills](.codex/skills/) remain source-controlled in this repository. Their marketplace, agent or API projections are derived, not competing authorities.

**Maintenance:** HTTP paths, authentication and response shapes are changed in the organization-root `FCIS-OPENAPI.json`; legacy domain OpenAPI is a pinned predecessor/projection, not another writable source. Canonical Skills `fcis-owner-access` and `fcis-go-runtime-migration` govern changes and verification.

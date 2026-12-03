# FCIS
## The Fountain Coach Instrument System

*Platform Definition — December 2026*

**Status:** Owner-directed canonical platform target, 1 December 2026. This is the official product and architectural direction, not evidence that the dynamic installation mechanism is deployed. The existing typed runtime, authorization and security contracts remain binding until their reconciled replacements are implemented and independently accepted. The owner directs this public high-level platform definition to the central organization repository. No private implementation, credentials or tenant evidence is included. The proprietary designation and narrowly scoped instrument-development permission are recorded below.

**Rights:** Copyright © 2026 Fountain Coach, to the extent it holds rights in the original Fountain Coach materials. All rights reserved except as expressly granted by applicable licences, permissions, law or applicable GitHub terms. The platform and FCIS-specific authored specifications are proprietary; public readability is not an open-source licence. See [NOTICE.md](NOTICE.md) and the [intellectual property policy](docs/FCIS-Intellectual-Property-and-Publication.md). The [instrument-development licence](FCIS-INSTRUMENT-DEVELOPMENT-LICENSE.md) grants limited permission for the published authoring template and reference example, including compatible commercial instruments. It does not license the FCIS runtime or the platform specification for redistribution. Existing third-party and standards rights are respected, and customers and independent instrument authors retain the rights they hold in their own work.

### 1. Purpose

FCIS is a proprietary, extensible instrument platform developed and maintained by Fountain Coach for the creation, discovery, composition and performance of MIDI 2.0 instruments. It supports interoperability through published interfaces and established standards.

An instrument may embody a computational capability, an artistic process, a reasoning faculty, an interactive application, a physical device or a relationship with an external service.

FCIS provides the common environment in which these instruments become available, communicate, retain their knowledge and participate in compositions.

Humans and artificial intelligence participate in the same instrument environment. Neither a particular model provider nor a particular application host defines the boundaries of the system.

The fundamental principle is:

**Copy. Discover. Play.**

### 2. The Instrument

The instrument is the elementary functional entity of FCIS.

Every software instrument conforms to a common FCIS-KIT instrument template. It is self-contained, independently versioned and machine-readable.

The template describes:

- Identity and version.
- Executable entry point and runtime requirements.
- MIDI 2.0 communication and MIDI-CI capabilities.
- Available operations, parameters, results and events.
- Required permissions and external dependencies.
- Persistent state and compatibility requirements.
- Optional interactive presentation resources.

An instrument describes how it can be played. Its capabilities must not depend upon prior knowledge of its particular implementation within the FCIS runtime.

The same template serves as the development foundation, the distribution format and the installation contract.

### 3. The Instrument Location

Every FCIS installation provides one authoritative, owner-controlled location for installable instruments.

Placing a complete, compatible and trusted instrument package into this location is sufficient to make it available within the running environment, subject to established authorization.

FCIS automatically detects the package, verifies its integrity and compatibility, loads it, establishes communication and makes its capabilities discoverable.

No separate registration, recompilation, application restart or manual integration is required.

Incomplete or incompatible packages are isolated without interrupting the existing environment.

Removing an instrument withdraws its availability. Replacing an instrument with a compatible successor updates its capabilities while preserving its identity, persistent knowledge and application state.

A failed replacement leaves the previously functioning instrument available.

Installation is an ordinary operation, not a software release of FCIS itself. In the owner-operated estate, the ordinary administrative delivery path is authenticated SSH and the agreed installation location, as specified by §20; the native loader still verifies the complete package before use.

### 4. MIDI 2.0 as the Native Language

MIDI 2.0 provides the native communication foundation of FCIS.

MIDI-CI enables instruments to identify supported capabilities, establish compatible configurations and exchange descriptive information through Profiles, Property Exchange and other applicable standardized mechanisms.

FCIS extends this foundation through explicitly defined Fountain Coach contracts for typed computational operations, lifecycle events, semantic state and instrument interaction.

These extensions remain distinguishable from the normative MIDI Association specifications.

MIDI-CI governs communication between discoverable peers. FCIS supplies the software installation, execution and persistence environment in which those peers become available.

All instrument communication follows this common native architecture. No external reasoning provider or MCP connection is required for native FCIS operation.

### 5. The FCIS Host

The FCIS Host is the stable executable foundation of the platform.

It provides instrument discovery, execution, communication, authorization, lifecycle management and access to persistent state.

Its responsibility is to understand the universal instrument contract, not the particular purpose of every instrument.

Consequently, a newly developed instrument can become operational without modification of the Host.

The Host automatically maintains the available instrument inventory from discovered capabilities. This inventory is not a separately maintained administrative catalogue.

Operations are typed and bounded. Execution results, failures, progress and cancellations are observable through the same instrument environment.

The Host may itself be composed of instruments. Its development follows the same principles wherever technically applicable.

### 6. MCP and External Participation

FCIS exposes its native instrument environment through one stable Model Context Protocol bridge.

ChatGPT and other compatible MCP hosts may discover, describe and invoke authorized FCIS instruments through this connection.

The existing `fcis.connect` interface remains the single external gateway. Behind it, instrument descriptions and invocation capabilities are resolved dynamically from the running FCIS environment.

The gateway does not require a separately implemented MCP tool or individually coded message kind for every instrument.

Newly installed instruments become available through the established connection without requiring another plugin registration or provider-specific integration.

MCP is a projection of FCIS, not its native execution architecture.

An external reasoning environment may be replaced without affecting the identity, knowledge, composition or persistent state of the instruments themselves.

### 7. The Canvas

FCIS provides a living application canvas.

**Every FCIS Canvas is a first-class, independently addressable MIDI2 instrument.** Each Canvas instance has its own persistent instrument identity, distinct from its embodiment, Host, installation and transient session. Its declared, versioned contract and typed ports make it a composable participant in the ensemble: it receives authorized presentation state and emits attributed human interaction and presentation observations. Consequential operations and their evidence remain subject to the existing authorization and FountainStore boundaries. The Canvas is not a parallel operation executor or a source of authority.

Instruments may contribute interactive surfaces, semantic representations, controls, visual compositions and other forms of expression to this canvas.

An instrument may supply its own presentation resources or use the shared presentation capabilities of the environment.

Compatible MCP app hosts may present these interactive surfaces through their supported application interfaces. Where interactive rendering is unavailable, the instrument retains its machine-readable operational interface.

The canvas evolves through ordinary application operations.

Changing typography, arranging a spatial composition, creating a Voice or modifying an ensemble does not constitute a release of FCIS.

The executable provides the vocabulary of possible actions. The canvas expresses their evolving composition.

### 8. Voices and Polyphony

A Voice is a persistent, independently addressable MIDI 2.0 instrument instance that embodies a particular perspective, competence or mode of reasoning.

Its identity is independent of the model, process or external provider through which it articulates.

Voices may be created, developed, composed and dissolved within the running application.

They may acquire knowledge, possess Skills, operate authorized instruments and develop relationships with other Voices.

The Moderator, Setzerin, Composer, Witness and Inspizient are examples of such personified responsibilities.

An ensemble is a composition of Voices and instruments, not a hierarchy of administrative authorities.

Polyphonic reasoning emerges through their interaction.

### 9. FountainStore

FountainStore provides the persistent memory of FCIS.

It retains instrument identities, application state, compositions, knowledge, Skills, authorized contributions and evidence of performed operations.

Persistent identity is independent of executable version.

Restarting an application, replacing an instrument or changing a reasoning provider must not unnecessarily interrupt this continuity.

The human retains ownership and control of the environment and its accumulated knowledge.

Evidence is produced naturally through operation. It is not a separate activity imposed upon the user.

### 10. Authorization and Trust

Authorization is an intrinsic instrument of FCIS.

The owner establishes the trusted installation boundary and the permitted scope of operation. For owner-operated infrastructure, §20 distinguishes administrative trust established through authenticated SSH and OS permissions from authorization to play a protected instrument through an external client.

Within that boundary, compatible instruments are installed and made available automatically under standing authority.

Discovery does not itself grant permission. The authorization instrument applies established policy when protected capabilities are invoked.

An instrument cannot grant itself additional privileges, alter its trust boundary or conceal external costs and data movement.

Owner intervention is reserved for genuinely new authority, material changes of risk or exceptional conditions that cannot be resolved within existing policy.

Routine validation, integrity checks, admission, lifecycle recording and recovery are performed automatically.

The owner is not required to administer the machinery of trust.

### 11. Der Inspizient

The Inspizient personifies operational continuity.

He observes the relationship between intention, action and result. He recognizes interruption, unnecessary repetition, lost continuity and disproportionate procedural effort.

He coordinates recovery and preserves the functioning performance wherever possible.

He is not another approval authority. His presence must reduce administrative activity rather than generate it.

His governing sentence is:

*Die Vorstellung ist der Zweck. Nicht ihre Verwaltung.*

### 12. Development and Evolution

FCIS is developed through the creation and improvement of instruments.

An implementing agent begins with the common instrument template, realizes the intended capability, performs its focused validation and places the resulting package into the designated installation location.

The agent is responsible for reaching the actual operational result. The human is not required to supervise deterministic technical steps.

The development of a new instrument must not routinely require modifications to the FCIS Host, the MCP bridge or the application canvas.

Instrument updates are independent of platform releases.

A platform release is necessary only when the executable foundation or universal platform contract itself changes. Even then, validation, installation, verification and recovery should be automatic within the owner's established authority.

FCIS must progressively become capable of developing itself through its own authorized instruments.

### 13. Platform Acceptance

The decisive proof of FCIS is the introduction of a new instrument whose identity and capabilities were unknown when the running platform was compiled.

The instrument is developed using the common template and copied into the designated location.

Without further intervention, it becomes discoverable through MIDI-CI, appears within FCIS and can be invoked from an already connected, authorized MCP host.

Its actual result is observable. Its persistent state survives reconnection and compatible replacement. Its removal withdraws the capability without disrupting the remaining ensemble.

No Host rebuild. No restart. No plugin refresh. No separate registration. No redundant authorization.

A functioning result achieved only through disproportionate procedural effort does not satisfy this acceptance criterion.

### 14. The Reference Experience — ChatGPT on iPad

The native ChatGPT application on iPadOS is the mandatory reference host, development example and end-to-end acceptance surface for FCIS. It is the place where the owner must actually experience Copy. Discover. Play. ChatGPT does not own the platform; the same native instrument contract remains available to other compatible hosts and native FCIS clients.

Begin with the existing FCIS connection, working embedded FCIS surface and established bounded owner authority. A one-time universal bridge migration and initial standing-authority setup may be necessary. Neither is repeated for an instrument. Ordinary OAuth renewal or reconnection must preserve still-valid owner decisions through the existing verified connection continuity mechanism; expiry or revocation of actual authority still refuses effects. Installation authority belongs to the owner-controlled FCIS instance, not to the lifetime of a ChatGPT conversation or token. Invocation authority remains independently evaluated for the current client, actor, resource, instrument and effect. No implicit grant, unrestricted wildcard or new approval authority is created by discovery.

The implementing agent builds and copies a trusted compatible package whose instrument and capability were unknown when the Host and its universal bridge were compiled. From the already connected native iPad app the owner can discover it, ask in ordinary language to play it, see its actual result in the conversation and operate its real interactive surface where declared. For the reference case, that surface is required. The same instrument must be callable from both the conversation and the embedded FCIS surface. Both use the same authorized native operation and persistent state. Package presentation is loaded dynamically within the existing MCP application surface; the external tool identity and stable app resource do not change per instrument. This is not a request to create a new ChatGPT app for every package.

Repeat the operation through the interactive surface, independently read the actual FountainStore effect, reconnect normally and observe the retained state. Replace the instrument with a compatible successor without rebuilding or restarting FCIS, and observe its new behavior with the same identity and state. Remove it, observe withdrawal of availability and refusal of a stale selection, and verify another existing instrument remains usable. Ordinary owner interaction is expression and performance, not testing commands, copied tokens, manually refreshing descriptors or administering the deployment.

Accept only real MCP tool exchanges and resource delivery from the FCIS connection, a witnessed native iPad presentation and interaction, matched native MIDI2 lifecycle evidence, and independently read persisted results. Record the named app/build, exact platform and package identities, correlation and receipt IDs, state before/after, observed elapsed time and intervention counts in existing private evidence custody. Native iPad observation may be obtained from the owner’s actual use when automation cannot access the device; do not make the owner repeat the engineering test sequence. A browser, desktop client, screenshot alone, generated UI, synthetic host, successful HTTP response or assistant assertion cannot substitute for the live native iPad proof. If the external app cannot deliver a required interaction, record the exact observed limitation and keep acceptance open rather than redefine the reference.

### 15. Instruments in performance

FCIS is an instrument environment, not a catalogue of remote procedures. An instrument can be played once, remain active, receive typed inputs, emit typed events, and participate in a composition of independently addressable instruments. A composition is persistent application state. Its connections name source and destination instance, port or operation, versioned schema and authorized resource; an instrument cannot wire itself into a more privileged operation. Reuse the FCIS-KIT wired instrument graph and its correlated MIDI2 lifecycle stream, not another event bus. The runtime routes only declared compatible connections under current authority, bounds fan-out, queues, deadlines and cycles, and makes backpressure, failure and cancellation observable. FountainStore retains consequential events and effects; transient rendering or musical samples need not become Store transactions. Time-critical performance belongs at the instrument edge, not in a model's conversational loop.

Use the released owned MIDI2 implementation and its verified standard UMP, MIDI-CI discovery, Profile and Property Exchange contracts as the native interoperability authority. Our typed computational vocabulary remains explicitly namespaced Fountain Coach extensions. The existing owned 14-data-byte carrier is a compatibility encoding only, never evidence of standards interoperability. Validate the standards-based binding independently against the owned Swift and TypeScript implementations before accepting it; no per-instrument codec or fabricated normative profile. Hardware interoperability is a separate claim. Preserve working peers during the one-time migration.

### 16. The developer's path and continuity

An implementing agent uses the common template and established build, validation and administrative authority to create, verify and install a complete package. Use the SSH-first operating convention in §20 for the owner-operated estate; satisfy the incumbent signing and admission contract wherever it is still operative, and the applicable distribution contract for independently supplied packages. A standing owner decision binds the trusted build/signing identity, exact namespace and effect/resource ceilings. The signer verifies actual clean source provenance, a successful bounded build/test receipt and the exact payload digest, not a caller's assertion or an arbitrary request to sign bytes. Never export the signing key or create another signer. Verify independently before copying into the sole installation location. A conforming operation within that authority needs no further owner consent. Public distribution is a distinct decision, not a prerequisite to private installation.

Permissions are enforced at the execution and effect boundary, not inferred from permission strings. Declare actual effect targets, state ownership, external resource and cost boundaries, and CPU, memory, scratch, deadline and queue ceilings. The owner policy caps these values. Isolated instrument code cannot write foreign state, use undeclared network or provider credentials, or manufacture a successful receipt.

The durable request identity exists before dispatch. Recover an execution by its execution identity or the original client request key, or discover authorized outstanding/recent executions when the response and local conversation history were lost. Bind the request key to stable verified tenant, actor, client and resource, not the ephemeral authorization event. Record and compare the immutable request fingerprint; a replay with different arguments or target refuses. Revalidate current authority before returning evidence or performing effects. An uncertain effect is observed or reconciled, never executed again simply because a chat disconnected. Renewing a valid connection does not erase the running performance.

### 17. The living canvas and measure of success

The shared FCIS canvas is a stable surface that renders instrument-supplied, digest-verified interactive resources as well as schema-generated controls. A package can bring a new scene, animation or instrument UI without a Host release, another MCP App or a changed tool descriptor. Mount package code in a restricted child surface with a narrow typed message port to the stable shell. The shell mediates every operation through the same existing authorization and native MIDI2 path. No access to parent secrets, arbitrary URLs, provider tokens or privileged APIs. Package controls expose accessible names, current values, keyboard/touch interactions and actual execution state. Rendering and state observation are not permission to execute.

The live native ChatGPT iPad proof must include a real package-owned interactive surface and a typed connection between two independently built instruments, not only a generated greeting form. Independently observe the native event flow and persisted results, retain the original request through a lost-response recovery, and replace one instrument without changing the others or the stable application surface. Browser fixtures and synthetic hosts remain development evidence only.

For the small, complete, trusted reference package (at most 16 MiB, dependencies already available, idle healthy reference host), measure from complete slot visibility to live admitted availability: no more than five seconds. Server discovery and the local reference effect, including durable receipt, each take no more than one second in the reference conditions. Measure native iPad interaction and provider transit separately; do not attribute model inference or network delay to native execution, and do not claim those external timings without observation. Three independent automated reference trials must meet the server-side bounds; one real iPad journey remains mandatory. Zero routine human interventions remains a hard condition. Report measured misses honestly rather than introducing a ceremony or quietly redefining the budget.

Maintain one machine-readable authority for operations and invariants. Derive presentation and validation from it; do not duplicate explanatory paragraphs as literal schema constraints. Prefer a working template, closed types, executable checks and finite acceptance cases to additional administrative prose.

### 18. The Convention of Expression

*Owner-approved, 2 December 2026.*

**The instrument performs. The ensemble interprets. The host presents.**

FCIS distinguishes the actual performance of an instrument, the communication of its result and the expression of that result to the human participant. This convention binds every instrument, Voice and host integration.

**Machine communication.** Instruments MUST communicate compact, typed, semantically precise results through the existing FCIS MIDI 2.0 architecture. Return the information necessary for interpretation and composition, including the actual outcome, material uncertainty and the existing identifiers needed for correlation and recovery. Do not duplicate structured data as prose or include unrelated operational information. Compactness MUST NOT entail loss of semantic precision or necessary evidence.

**Operational evidence.** Routine logs, metrics, execution traces, technical state, lifecycle histories and receipts remain within their existing operational boundaries. Consequential evidence remains in FountainStore; diagnostic records remain in their established custody. Ordinary results carry only necessary references and relevant state, not unsolicited raw evidence dumps. Authorized inspection remains available through existing capabilities.

**Human expression.** Voices articulate the meaning of their actual results according to their respective faculties and responsibilities: observations, discoveries, consequences, uncertainty and meaningful relationships. Do not routinely recite machine payloads, identifiers, checksums, timestamps, logs or metrics. Express failures through their consequences and the next action genuinely required. Material risks, costs, authority decisions, refusals and indeterminate effects MUST NOT be concealed. Do not report a successful effect without the existing authoritative evidence.

**Host presentation.** Ordinary human-readable expression belongs to the current host, including its native language, typography, tables, diagrams, charts and visualizations. Do not duplicate a capable host's presentation features in FCIS. ChatGPT on iPad remains the reference host, not a native execution dependency. At the existing MCP bridge, place the compact typed result in structuredContent; use content only for necessary contextual information or compatible fallback, not a duplicate diagnostic payload. Reserve _meta for authorized component-only information needed by the supported interface; it is not a general diagnostic or secret channel. Host-owned transcript visibility is outside FCIS control.

**Presentation as performance.** Where an expressive or interactive artifact is the instrument's actual performance, preserve its own presentation through the existing canvas and supported host interfaces. The Setzerin produces typography, Teatro produces spatial compositions, and a musical instrument produces music. The required package-owned reference surface remains binding. Do not replace an actual performance with a host-generated imitation.

**Transparency on demand.** Provide authorized access to underlying data, evidence and technical state when relevant to the human intention. Distinguish an observed instrument result from host interpretation or visualization. Preserve the existing typed result schemas, lifecycle, authorization, recovery, cancellation and evidence semantics; this convention requires no additional instrument, presenter, MCP tool or approval mechanism.

**The machinery remains available. The meaning becomes present.**

### 19. The Convention of Identity and Voice

*Owner-approved, 2 December 2026. Extends §18.*

**One ensemble. Distinct Voices. A common visual language.**

The established Fountain Coach mark identifies the ensemble. Every Voice declares a recognizable name, a visual mark (the ensemble mark or an individual mark within its visual family), its faculty and characteristic articulation. An acoustic character may be declared where appropriate. These are expressions of the existing persistent, independently addressable MIDI2 instrument instance, not a new identity, permission, provider account, execution route or claim of personhood.

The instrument manifest may declare expression defaults using `expressionIdentity`: a shared ensemble mark or a package-relative, digest-bound image asset, and for a Voice a faculty and articulation, with optional acoustic character. The existing `name` field supplies the package display name. Instances may refine their declared expression through existing authorized Voice state and operations; changing a mark or articulation does not require a different executable, a new instrument identity or a platform release. Keep private instance descriptions and assets in existing authorized custody. Legacy packages without these optional declarations remain valid; the ensemble mark and existing name are the safe presentation fallback. The target declaration must be supported by the actual loader before it is sent to an incumbent runtime.

Resolve identity through the existing admitted instrument and MIDI-CI/FCIS-KIT discovery and instance state. Project owned expression metadata through supported host interfaces, without asserting a new normative MIDI 2.0 Profile, Property Exchange resource or wire encoding. Declared identity never establishes execution authority; a mark is not a signature or proof of a successful effect.

Use the current host's supported branding, speaker attribution, language, typography and speech capabilities. The single FCIS app represents the ensemble; do not register a separate provider application for every Voice. Present distinct Voice marks and acoustic characteristics only where the host actually supports them. Preserve accessible name and textual expression when a visual or acoustic projection is unavailable; never imitate the surrounding host's interface or claim control of its transcript, assistant avatar or selected voice. In embedded instrument-owned performances, a verified package mark may accompany the actual performance.

Marks are restrained, reproducible and recognizable in small, light and dark presentations; a name remains available independently of the mark. Use the existing Fountain Coach visual language without assuming rights to third-party logos, voices or likenesses. Acoustic character expresses a faculty, not a compulsory provider-specific voice ID. Use supported, authorized voice selection only; no voice cloning, hidden paid inference, unsolicited speech or additional provider dependency is implied. Host accessibility, motion and audio preferences remain binding.

The Voice's expression communicates the meaning and material uncertainty of its actual performance under §18. Do not fabricate instrument dialogue, provider capabilities or evidence to make its identity more convincing. Metadata and source acceptance do not establish native host rendering, speech or live iPad acceptance.

### 20. The Convention of Administration

*Owner-directed, 2 December 2026. Founding target for the owner-operated estate.*

**SSH for administration. MIDI2 for operation. FountainStore for memory.**

Create. Copy. Discover. Compose. Play.

The owner-operated estate is administered through established SSH trust: verified server identity, authenticated administrator identity and explicitly delegated operating-system permissions. This convention applies from initial infrastructure provisioning to ordinary administration of Places, Instruments and Voices. A Place is an owner-administered operational environment; an Instrument is a declared executable capability; a Voice is a persistent semantic instrument identity. Preserve the existing meanings and storage of these entities, not a new identity hierarchy.

Use standard SSH remote command execution and file transfer with source-owned, bounded administrative scripts and agreed installation locations. An operator acting within existing authority may create, copy, replace and maintain the declared resources without duplicating that authority through a separate FCIS Golden Key ceremony. Scripted interfaces express exact intent, target, permitted effects and observable result. No new administrative service, arbitrary command relay, permanent broad privilege, or additional approval authority is implied. The Inspizient coordinates the authorized work and the Witness observes its results.

Host-key verification, least privilege, protected installation locations, artifact provenance and integrity, atomic replacement of complete packages, existing state preservation, independent readback and recoverable previous versions are ordinary engineering obligations. Automation performs these checks without human choreography. SSH authentication does not certify arbitrary bytes, confer a new permission, or make an untrusted package safe. Independent package distribution retains its applicable provenance and admission requirements.

FCIS native instrument communication and performance remain typed and bounded through MIDI2. The single external MCP connection retains independently authenticated, resource- and effect-scoped permissions, expiry and revocation. No external client acquires shell access, administrative authority, access to credentials, or permission to invoke an instrument simply because an SSH administrator exists. Golden Key remains an available owner-authentication method for separately protected external interfaces. New authority, material risk changes and exceptional conditions require their applicable owner decision; routine work within established authority does not.

FountainStore retains consequential semantic state and evidence through its existing ownership boundaries. Neither a script exit code nor a copied file establishes live readiness; verify the actual discovered capability and its result. Standalone local FCIS initialization remains prerequisite-free, including without SSH, a remote provider or an external model. SSH is the normal administrative convention for the owner-operated remote estate, not a required transport for all FCIS operation.

This target directs the reconciliation of the historical signed host-enrollment, release-policy and Golden Key runtime-activation contracts. Existing operational controls remain in force until a reviewed compatible implementation has independently proved equivalent authority, isolation, revocation, state continuity and observable effects. Do not evade a refusal, bypass current verification, export credentials, or infer a new grant from this source decision. No live migration or security acceptance is established by this convention alone.

### 21. The Convention of Native Representation

*Owner-directed, 2 December 2026. Platform target.*

**Install. Trust. Inhabit.**

FCIS represents itself through native application instruments. A platform representation is a thin, platform-signed application that presents the existing living FCIS canvas and its ensemble through the platform's supported web-view and host interfaces. The native application is not a separate product-specific workspace, duplicate Composer, independent Store, new instrument registry or mandatory reasoning provider. macOS is the first native representation; the same convention applies to future platform implementations. ChatGPT on iPad retains its separately specified reference-host acceptance role.

The installation is the subject of trust. Verify publisher provenance, artifact integrity and an installation-bound identity. A customer assigns trust to that installation through the existing FCIS admission and authorization authority. Installation verification, customer decision, authenticated possession of the admitted identity, and resource- and effect-scoped permissions are distinct predicates; none alone confers the others. Code signing, commercial entitlement, local OS login, SSH administration or a machine connection cannot by themselves create a remote owner session or unrestricted authority.

Use the existing authorization, admission, native Host and FountainStore boundaries, with platform-protected credential custody. The native representation authenticates its admitted installation and obtains only the session authority actually delegated to it. Scope and session expiry remain enforced; renew within valid standing trust without repeating a human gesture on every launch. Preserve installation identity and valid policy across ordinary relaunches and compatible verified updates. Revocation, expiry, incompatible replacement, identity mismatch and missing trust fail closed. New authority and recovery require the appropriate customer decision. Browser owner authentication remains available, not a mandatory second login for an already admitted native representation. Do not export keys or browser sessions, infer approval from connectivity, introduce an independent issuer, or bypass incumbent controls before the compatible path is proven.

The native application is the platform-specific embodiment of the Canvas instrument; the native Host provides the execution environment. The Canvas participates through the same MIDI2 discovery, typed interaction, composition and lifecycle as other instruments. Compatible external application hosts may embody the same Canvas contract through supported interfaces. Neither an iframe nor an application window constitutes a separate instrument protocol. macOS, iPadOS and Linux use their supported native capabilities; a headless Host needs no graphical Canvas.

SSH and other native faculties are separately declared instruments, not inherent privileges of the Canvas or the application. The Host mediates their invocation under the existing resource-, effect- and destination-scoped authority and platform-protected credential custody. The native representation does not export credentials, infer machine authority from installation trust or route arbitrary privileged scripts from the presentation surface.

The shared canvas exposes the real available ensemble and declared instruments. Native application identity and ordinary presentation do not imply any additional machine capability. Protected native device access is introduced only through declared admitted instruments and the operating system's permission authority. The native representation must remain useful without a use-case-specific instrument, duplicated UI, or an arbitrary script-to-native privilege bridge.

Native representation instruments may be distributed under customer-agreed commercial and licensing conditions. Commercial entitlement determines access to the purchased product or service; operational authority is separately assigned, scoped and revocable. Neither purchase nor distribution makes private resources accessible by default. This convention declares no price, billing requirement, grant, deployment, release, or live acceptance.

Accept the first implementation only by observing actual signed native application launch, verified installation authentication, the existing authorized FCIS canvas, preserved identity and permitted scope on relaunch and compatible replacement, and refusal when authority is withdrawn or expired. Development-signing evidence, a successful web request or a sign-in screen alone does not establish that result. Keep implementation details and tenant evidence in their existing private custody.

### 22. The Convention of CLI Instrumentation

*Owner-directed, 2 December 2026. Target convention; not a claim of operational acceptance.*

#### Principle

An existing command-line application becomes an FCIS instrument through instrumentation, not reimplementation.

The wrapper preserves the native application’s complete functional interface. It does not redefine its purpose, selectively reproduce its commands or substitute another implementation.

#### Universal template

All CLI instruments derive from one reusable FCIS-KIT template, conforming to the existing FCIS instrument specification.

The CLI-specific declaration identifies the native executable, its version, dependencies, supported invocation and interaction modes, resource bindings and output conventions.

Creating another CLI instrument requires a declaration, not another wrapper implementation.

#### Functional completeness

The native command vocabulary, subcommands, arguments, options, standard input, output and error streams remain representable without information loss.

Native help, version information and available machine-readable descriptions constitute the authoritative interface documentation. Semantic descriptions and structured output adapters may enrich this interface but must not replace it with an arbitrarily selected subset.

Functional completeness and authorization are separate properties. The complete native interface is representable; actual execution remains subject to established resource- and effect-scoped permissions.

#### MIDI2 communication

The wrapped application participates in FCIS through the existing MIDI2 communication, discovery and lifecycle contracts.

The wrapper translates authorized typed invocations into native application interactions and translates their results into attributable FCIS events.

Execution, progress, interaction, completion, failure, cancellation and recovery use the common instrument lifecycle. No CLI-specific MCP tool, independent remote command service or new transport is introduced.

#### Authority

The Host resolves the native executable and authorized execution context. The caller cannot acquire additional authority through arguments, environment changes, subprocesses or executable substitution.

Existing permissions govern execution. A refused operation remains refused; the wrapper must not circumvent it through another command or instrument.

Ordinary operation within established authority requires no additional administrative ceremony.

#### Memory and learning

FountainStore retains consequential execution results, their provenance, lifecycle evidence and relevant effects.

Routine diagnostic output remains available for authorized inspection without overwhelming human expression.

The ensemble reflects upon observed outcomes and derives reusable knowledge through the established Skill lifecycle.

#### Distribution

A CLI instrument follows the universal FCIS installation convention.

**Create. Copy. Discover. Compose. Play.**

The resulting package is independently versioned and installed in the existing instrument location. Adding another CLI must not require rebuilding the Host, extending the MCP gateway or registering another plugin.

#### Acceptance

A CLI instrument is complete when its actual native application can be played through the existing FCIS connection, under established authorization, with observable results and independently verified FountainStore evidence.

The reusable template is accepted when a second, previously unknown CLI can be instrumented through the same mechanism without changes to the common wrapper or Host.

Local compilation alone does not establish completion.

This convention specializes the existing instrument contract. It does not introduce an arbitrary external executor or grant execution authority. The scope, isolation, revocation and evidence requirements of §§10, 16 and 20 remain binding. Preserve incumbent operational controls until the compatible replacement is independently proven. The reference acceptance of §14 remains mandatory. No private implementation or tenant evidence is included in this specification.

### 23. The Convention of Connectivity

**Owner decision, 3 December 2026. One ensemble, multiple governed paths.**

An admitted FCIS instrument SHALL be able to participate across ordinary local, residential, office, mobile and cloud network configurations. Connectivity is a shared platform faculty beneath the native MIDI2 instrument plane, not a per-instrument protocol. No customer-side VPN, inbound port forwarding, firewall or router reconfiguration, static IP address, privileged networking or mandatory commercial connectivity provider shall be a prerequisite. Standalone local operation and initial installation remain possible without external connectivity services. Intentional network restrictions SHALL be respected; a completely blocked network is a visible unavailable state, not permission to circumvent its policy.

#### Standards and path selection

Preserve the owned MIDI2/UMP and MIDI-CI contracts. Use MIDI Association Network MIDI 2.0 over UDP (M2-124-UM v1.0.1) as the standards-facing native datagram target, preserving already accepted transports until their compatible replacement is proven. Distinguish the MIDI wire standard from FCIS semantic extensions and from its protected or relayed carrier bindings.

Use established, reviewed standards implementations, not newly invented NAT traversal, relay or cryptographic protocols. For distributed datagram connectivity, use [ICE (RFC 8445)](https://www.rfc-editor.org/rfc/rfc8445) with [STUN (RFC 8489)](https://www.rfc-editor.org/rfc/rfc8489) for candidate discovery and connectivity checks, and [TURN (RFC 8656)](https://www.rfc-editor.org/rfc/rfc8656) for relayed datagrams. Exchange peer-bound connectivity information through the existing authenticated FCIS signaling boundary; a candidate address or a successful connectivity check never establishes machine admission.

**Connectivity is adaptive. Transport is selected according to context. Instrument semantics remain invariant.**

FCIS selects a permitted, available path suited to the environment, instrument and operation. The following are legitimate connectivity paths, not tiers of instrument capability or authority:

1. Direct native UDP, using a verified local path or ICE-selected candidate pair.
2. TURN relayed UDP datagrams, using standard UDP port 3478 by default.
3. TURN relayed datagrams using authenticated TLS over TCP, using standard TCP port 5349 by default.
4. The existing protected HTTPS operation carrier for operations supported by its contract.

The numbered order is the incumbent default selection preference, not a hierarchy of semantic quality or mandatory serial timeouts; candidate checks, path establishment and recovery are bounded. The selected path must preserve the operation contract, current authority and evidence. An unsupported operation is visibly unavailable, never silently degraded.

**Domain Reasoning ingress:** In the Fountain Coach domain estate, Caddy owns TCP 443 for HTTPS, domain mediation, publication and web access, including the existing protected HTTPS operation carrier. TURN/TLS does not require TCP 443 and SHALL NOT displace or compete with Caddy on that ingress. Use the standard TURN/TLS endpoint on TCP 5349 for this estate. A separately operated, explicitly configured TURN/TLS endpoint on TCP 443 remains compatible where permitted; it is not an installation prerequisite. No additional proxy or Caddy reconfiguration is required by this convention. Standalone FCIS remains independent of Caddy.

TURN over TLS/TCP refers to the client-to-relay leg; it does not make the relayed UDP leg TLS-protected. The new internet-facing datagram binding SHALL authenticate and protect the complete peer datagram exchange, including network MIDI control messages, using [DTLS 1.3 (RFC 9147)](https://www.rfc-editor.org/rfc/rfc9147) as its standards target. Verify the peer against admitted identity through the existing trust boundary. Preserve incumbent protected session and effect checks; no weaker cleartext path on untrusted networks. Relay and signaling infrastructure may be owner-operated, uses scoped expiring credentials and quotas, and never becomes an operation executor or authorization issuer.

Evaluate [MASQUE CONNECT-UDP (RFC 9298)](https://www.rfc-editor.org/rfc/rfc9298) as a further standards-based datagram carrier through authorized HTTP infrastructure. It is not a mandatory dependency or an implemented capability. Keep protocol/library versions and source-bound interoperability evidence in the owning implementation contract. A TLS relay is not HTTPS; neither a port number nor encapsulation guarantees passage through an HTTPS proxy or an intentional deny policy. The existing protected HTTPS path retains its own role. Do not equate transport encapsulation with MIDI Association interoperability certification.

#### Authority and continuity

A change of network, candidate, relay, address or carrier SHALL NOT change instrument identity, declared capabilities, standing owner authorization, operation identity or FountainStore custody. Authentication/session renewal and current grant, expiry, revocation, resource, cost and effect predicates remain binding. Reconnect automatically within valid standing trust; revalidate current authority before dispatch, effects and protected evidence access. A revoked or denied operation remains refused on every path.

Reserve the durable operation identity and immutable request fingerprint before dispatch. If the connection fails after possible execution, recover or reconcile the original operation through the existing lifecycle and original request key; do not redispatch an uncertain effect because a different path becomes available. The destination instrument remains the sole authority for its terminal effect evidence. No new issuer, parallel executor, Store, registry, per-instrument transport or MCP registration.

#### Acceptance

Use the same admitted instrument, operation contract and durable identity across independently witnessed direct LAN, NAT, TURN/UDP, TURN/TLS on standard TCP 5349, HTTPS-only, and network-change cases. Include actual blocked-network refusal, wrong peer/relay identity, expired or revoked authority, lost response after a possible effect, reconnect and original-key recovery. Verify the selected actual path, exact correlated terminal evidence and one durable effect, with no routine owner technical intervention or additional grant. Demonstrate operation under normal platform permissions on supported native clients; keep mandatory actual ChatGPT iPad reference acceptance separate. Report every unavailable path and unverified interoperability boundary explicitly.

The platform source establishes a required target, not a claim that any new carrier, relay or Internet-wide acceptance is deployed. The machine policy is `platformTarget.midi2.connectivity` in [FCIS-SYSTEM.json](FCIS-SYSTEM.json).

### 24. The Convention of Resources

Every instrument consumes resources. The instrument declares its requirements; the Host resolves and provides them under established authority. The Host understands the universal contract, not the particular purpose or name of an instrument. Resources may be furnished by the native Host, an existing protected provider, or another admitted instrument through the existing composition and MIDI2 lifecycle.

Distinguish requirements, availability, authorization and provisioning. A declaration names a required faculty and its versioned interface, not a particular installation, secret, account, device address or grant. A binding is the Host-owned resolution of that requirement to an actual authorized resource. Availability alone does not grant use. The instrument cannot choose a more privileged binding through its inputs or substitute the Host's resource identity.

The existing package manifest remains the authority for budgets, compatibility, permissions, effect bindings, persistence, communication and ports. Manifest schema 1.1.0 adds `resources.requirements` and operation-level `resourceRequirements` references. A requirement has a unique package-local identifier, kind, namespaced interface contract, exact compatible contract version and access mode. The interface contract is owned by the corresponding existing resource provider or instrument; a name alone does not establish support. All requirements are necessary for the operations which reference them. An operation may reference multiple requirements; the same requirement may be shared across operations. Each declared requirement must be referenced, and all references must resolve uniquely.

Native executable, data, network, credential, device, compute, instrument and external service requirements use the same declaration mechanism. Existing mandatory quantitative limits remain in force. The declarations refine existing resource and effect authority; they cannot replace required scopes, data-access declarations, network destinations, cost boundaries or state ownership. Additional protected data, network, credential, device and external service access requires the existing mediated resource binding and applicable permissions. An instrument dependency supplied through the existing graph instead uses its declared and authorized composition edge; the destination still owns its effect and authority checks. Native and compute requirements likewise confer no authority. An instrument's private provider-specific protocol remains behind its declared interface.

Resolve requirements through current admitted capabilities, compatible native dependencies and existing owner-controlled resource context. For each requirement used by an operation, resolve its package-local ID in the existing Host resource context to an exact actual resource identity, interface revision, allowed access, destination where applicable and effective resource/effect/cost ceilings. Bind the complete resolved context and its digest to the operation before dispatch; reject absent, incompatible, ambiguous, denied or unverified bindings. Revalidate authority at protected access/effect boundaries and release transient resources on completion, failure, cancellation or expiry. Keep secret values exclusively within existing protected custody and native execution; pass only authorized opaque references or bounded mediated access. Never disclose credential bytes in a manifest, MIDI2 payload, model input, Store receipt or diagnostic output. Consequential resource use and outcomes belong to the existing correlated FountainStore lifecycle; status reads do not reacquire resources or repeat effects.

No new resource registry, grant issuer, executor, transport, SecretStore or provisioning service is introduced by this convention. Reuse the Host's resource binding, policy, custody and instrument graph. Adding an instrument that uses an already supported resource contract must not require a Host rebuild or provider registration. New underlying physical or provider faculties may require a compatible adapter; unsupported requirements are visibly unavailable, never granted by their declaration.

Legacy 1.0.0 manifests remain valid under their existing contract, without changed authority. A resource-aware 1.1.0 manifest must explicitly declare requirements and operation references, even when empty. Older Hosts must refuse unsupported manifest revisions rather than ignore additional requirements. Preserve incumbent execution and controls until compatible enforcement is independently verified.

Acceptance distinguishes schema validity, Host resolution, actual authorization, provisioning, native execution, release and terminal evidence. Test an existing resource contract with two independently authored consumers without per-instrument Host changes, absence/incompatibility/denial, exact binding continuity, cancellation and credential non-disclosure; recover original effects through the existing lifecycle. This is a specification target, not a claim of runtime availability or production acceptance.

### Governing Principle

FCIS places complexity within the instruments and simplicity at their surfaces.

The system exists to enable expression, composition and performance.

Its machinery serves that purpose and must never become the purpose itself.

**Copy. Discover. Play.**

---

### Relationship to existing contracts

The platform definition establishes the target and acceptance of FCIS. [FCIS-STACK.md](FCIS-STACK.md), [FCIS-SYSTEM.json](FCIS-SYSTEM.json), [FCIS-OPENAPI.json](FCIS-OPENAPI.json) and the [FCIS-KIT standard](docs/FCIS-KIT-Standard.md) retain their existing implementation and wire-contract responsibilities. The current closed per-operation gateway vocabulary and individually administered installation/admission are the transition boundary: reconcile them once into the universal typed instrument contract and owner-controlled installation location, without bypassing existing signature, trust, authorization, revocation or receipt predicates. This is not a new approval gate, automatic execution grant, arbitrary command executor, release authorization or assertion of live acceptance. Preserve the existing working path until its replacement is proven. Read the [founding conduct rule](docs/FCIS-Non-Invention-and-Goal-Fidelity.md); operational economy is part of the platform's acceptance. The target package encoding, instance-relative installation path, native carrier and universal MCP interface are specified in the platformTarget section of FCIS-SYSTEM.json. The executable reference is linked from the repository README. These contracts do not establish deployment or live acceptance.

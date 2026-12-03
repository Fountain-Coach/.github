# Executable FCIS instrument reference

The original published authoring reference and template are available under the [FCIS Instrument Development Licence 1.0](../../FCIS-INSTRUMENT-DEVELOPMENT-LICENSE.md). FCIS itself remains proprietary. Existing third-party rights are preserved.

This is a synthetic authoring reference for the [platformTarget.protocol](../../FCIS-SYSTEM.json), not a new runtime, production admission or proof of normative MIDI interoperability. It uses the owned FCIS software-peer v1 compatibility encoding, not normative MIDI2 evidence. The target v2 carrier must be bound once to the released owned MIDI2 implementation, verified independently against Swift and TypeScript, and use existing authorization/Store mechanisms. Do not copy the fixture codec into the standards lane.

Build an unsigned package for the local target:

    python3 examples/fcis-instrument/build.py --output /tmp/hello-packages --source-revision $(git rev-parse HEAD)

The output is example.hello.fcis with manifest.json, bin/instrument and local JSON schemas. It is not installable until the exact manifest is signed by the existing authorized package signing custody. Copying an unsigned package must never activate it. Do not copy fixture signatures or fixture keys into an owner installation.

Run the reference conformance test:

    python3 examples/fcis-instrument/test_reference.py

The test starts the actual compiled peer through private stdio, negotiates the owned Profile and PE resource, sends a native UMP capability invocation, checks its typed prepared replacement, then starts a second process with a retained state snapshot and checks the next counter. The test Host is not FountainStore, does not implement authorization, and cannot prove actual loader, persistent commit or MCP live acceptance. A separate ephemeral Go fixture verifies exact manifest signature and tamper rejection; it does not issue production authority.

For a new instrument: replace the example identity, operation schemas and owning implementation, keeping the universal peer interface. Package the complete verified payload using the build recipe; use the existing owner-authorized signing/build lane. Do not edit the FCIS Host or MCP bridge per instrument. The next live acceptance is the unknown-instrument hot-install/invoke/replace/remove journey in FCIS-SYSTEM.json.

## Reference host: the native ChatGPT iPad app

The mandatory end-to-end example is the owner's actual native ChatGPT iPadOS application, connected to the existing FCIS MCP App. See the [machine-readable referenceHost acceptance](../../FCIS-SYSTEM.json). This local fixture is only a development aid; it does not establish that experience.

After the one-time universal bridge and standing-authority setup, the implementing agent creates a fresh reference package, signs it through existing authorized custody and copies it into the designated installation slot. The owner asks ChatGPT to discover the new instrument and play it with a name such as Ada. The actual returned greeting and persistent count must be visible (count 1). The owner uses the name field and Play action within the existing embedded FCIS surface (count 2). The package supplies presentation/index.html with a real interactive control and visual response to observed count. The stable FCIS shell must mount the verified child surface using the specified private message port, without a new app resource or registration. The agent independently reads the Store receipts and state, verifies ordinary reconnect/renewal, performs compatible replacement (next play count 3, successor behavior), removes the slot, and verifies stale-call refusal and an incumbent instrument.

No owner shell command, token copying, separate app registration, per-package approval, rebuild, restart, plugin refresh or repetitive test-harness interaction is permitted during the live case. No browser, desktop or synthetic host substitutes for the native iPad proof. The actual embedded UI, loader, standing authorization and live Store integration must still be implemented and witnessed.

The fixture also builds a separate receiver using build.py --receiver with a distinct instrument ID and operation schema, and passes the sender's typed prepared event over actual UMP to it. This is a fixture-controlled handoff, not a live graph or Store receipt. The refined live journey installs that second independent instrument with a compatible typed input, wires the declared edge, witnesses a child effect without model mediation, and loses the first invocation response intentionally to prove durable request recovery. Use the existing trusted Build/signing custody and exact independent evidence to sign the package without another owner approval. That pipeline, the standards binding, graph routing, live surface mount and native Store transaction remain implementation targets. Measure the 5-second activation and 1-second discovery/reference-effect bounds on three automated trials; the real native iPad proof is still required. The fixture never establishes these runtime claims.

### Resource-aware authoring (manifest 1.1.0)

The runnable reference deliberately remains a 1.0.0 manifest. To author a
1.1.0 package, retain all existing fields and budgets, set
`schemaVersion` to `1.1.0`, add `resources.requirements`, and add
`resourceRequirements` to every operation. Use empty arrays if there are no
additional requirements. An illustrative audio-input requirement (a declaration,
not an assertion that the contract is installed):

```json
{
  "id": "audio-input",
  "kind": "device",
  "contract": "example.audio.capture",
  "version": "1.0.0",
  "access": "read"
}
```

The operation lists `"resourceRequirements": ["audio-input"]`. The real
provider must own and implement that exact interface. A protected device or
external effect retains its existing mediated resource binding, permission
and current authorization. No path, token or account secret belongs in this
declaration. Do not copy a resource-aware package to an older Host expecting it
to work; enforce the new contract first. See Platform §24 for resolution,
lifetime and evidence requirements.

# Executable FCIS instrument reference

This is a synthetic authoring reference for the [platformTarget.protocol](../../FCIS-SYSTEM.json), not a new runtime, production admission or proof of normative MIDI interoperability. It uses the owned FCIS software-peer UMP encoding; the production Host must reuse its existing native codec and authorization/Store mechanisms.

Build an unsigned package for the local target:

    python3 examples/fcis-instrument/build.py --output /tmp/hello-packages --source-revision $(git rev-parse HEAD)

The output is example.hello.fcis with manifest.json, bin/instrument and local JSON schemas. It is not installable until the exact manifest is signed by the existing authorized package signing custody. Copying an unsigned package must never activate it. Do not copy fixture signatures or fixture keys into an owner installation.

Run the reference conformance test:

    python3 examples/fcis-instrument/test_reference.py

The test starts the actual compiled peer through private stdio, negotiates the owned Profile and PE resource, sends a native UMP capability invocation, checks its typed prepared replacement, then starts a second process with a retained state snapshot and checks the next counter. The test Host is not FountainStore, does not implement authorization, and cannot prove actual loader, persistent commit or MCP live acceptance. A separate ephemeral Go fixture verifies exact manifest signature and tamper rejection; it does not issue production authority.

For a new instrument: replace the example identity, operation schemas and owning implementation, keeping the universal peer interface. Package the complete verified payload using the build recipe; use the existing owner-authorized signing/build lane. Do not edit the FCIS Host or MCP bridge per instrument. The next live acceptance is the unknown-instrument hot-install/invoke/replace/remove journey in FCIS-SYSTEM.json.

## Reference host: the native ChatGPT iPad app

The mandatory end-to-end example is the owner's actual native ChatGPT iPadOS application, connected to the existing FCIS MCP App. See the [machine-readable referenceHost acceptance](../../FCIS-SYSTEM.json). This local fixture is only a development aid; it does not establish that experience.

After the one-time universal bridge and standing-authority setup, the implementing agent creates a fresh reference package, signs it through existing authorized custody and copies it into the designated installation slot. The owner asks ChatGPT to discover the new instrument and play it with a name such as Ada. The actual returned greeting and persistent count must be visible (count 1). The owner uses the name field and Play action within the existing embedded FCIS surface (count 2). The shared surface can generate these controls from the reference descriptor without a new app resource or registration. The agent independently reads the Store receipts and state, verifies ordinary reconnect/renewal, performs compatible replacement (next play count 3, successor behavior), removes the slot, and verifies stale-call refusal and an incumbent instrument.

No owner shell command, token copying, separate app registration, per-package approval, rebuild, restart, plugin refresh or repetitive test-harness interaction is permitted during the live case. No browser, desktop or synthetic host substitutes for the native iPad proof. The actual embedded UI, loader, standing authorization and live Store integration must still be implemented and witnessed.

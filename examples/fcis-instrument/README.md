# Executable FCIS instrument reference

This is a synthetic authoring reference for the [platformTarget.protocol](../../FCIS-SYSTEM.json), not a new runtime, production admission or proof of normative MIDI interoperability. It uses the owned FCIS software-peer UMP encoding; the production Host must reuse its existing native codec and authorization/Store mechanisms.

Build an unsigned package for the local target:

    python3 examples/fcis-instrument/build.py --output /tmp/hello-packages --source-revision $(git rev-parse HEAD)

The output is example.hello.fcis with manifest.json, bin/instrument and local JSON schemas. It is not installable until the exact manifest is signed by the existing authorized package signing custody. Copying an unsigned package must never activate it. Do not copy fixture signatures or fixture keys into an owner installation.

Run the reference conformance test:

    python3 examples/fcis-instrument/test_reference.py

The test starts the actual compiled peer through private stdio, negotiates the owned Profile and PE resource, sends a native UMP capability invocation, checks its typed prepared replacement, then starts a second process with a retained state snapshot and checks the next counter. The test Host is not FountainStore, does not implement authorization, and cannot prove actual loader, persistent commit or MCP live acceptance. A separate ephemeral Go fixture verifies exact manifest signature and tamper rejection; it does not issue production authority.

For a new instrument: replace the example identity, operation schemas and owning implementation, keeping the universal peer interface. Package the complete verified payload using the build recipe; use the existing owner-authorized signing/build lane. Do not edit the FCIS Host or MCP bridge per instrument. The next live acceptance is the unknown-instrument hot-install/invoke/replace/remove journey in FCIS-SYSTEM.json.

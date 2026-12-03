#!/usr/bin/env python3
"""Validate prerequisite-free FCIS source specification, not Go/runtime/production.

Uses only Python's standard library and the exact committed organization files.
Every failure refuses source admission. This is NOT an executable conformance test.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ROOT / "FCIS-SYSTEM.json"
SCHEMA = ROOT / "FCIS-SYSTEM.schema.json"
OPENAPI = ROOT / "FCIS-OPENAPI.json"
STACK = ROOT / "FCIS-STACK.md"
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


def reject(message: str) -> None:
    raise ValueError(message)


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj = {}
    for k, v in pairs:
        if k in obj:
            reject(f"duplicate JSON key: {k}")
        obj[k] = v
    return obj


def load(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(value, dict):
        reject(f"expected JSON object in {path.name}")
    return value


def blob_sha(path: Path) -> str:
    content = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(content)).encode() + b"\x00" + content).hexdigest()


def schema_validate(value: object, rules: dict, schema: dict, at: str = "$") -> None:
    if "$ref" in rules:
        ref = rules["$ref"]
        if not ref.startswith("#/$defs/"):
            reject(f"{at}: unknown schema reference {ref!r}")
        name = ref[len("#/$defs/"):]
        if name not in schema["$defs"]:
            reject(f"{at}: undefined schema reference {ref!r}")
        return schema_validate(value, schema["$defs"][name], schema, at)
    types = {
        "object": lambda x: isinstance(x, dict),
        "array": lambda x: isinstance(x, list),
        "string": lambda x: isinstance(x, str),
        "integer": lambda x: isinstance(x, int) and not isinstance(x, bool),
        "boolean": lambda x: isinstance(x, bool),
    }
    if "oneOf" in rules:
        matches = 0
        for choice in rules["oneOf"]:
            try:
                schema_validate(value, choice, schema, at)
                matches += 1
            except ValueError:
                pass
        if matches != 1:
            reject(f"{at}: expected exactly one matching alternative")
    if "type" in rules and not types[rules["type"]](value):
        reject(f"{at}: expected {rules['type']}")
    if "const" in rules and value != rules["const"]:
        reject(f"{at}: expected fixed value {rules['const']!r}")
    if "enum" in rules and value not in rules["enum"]:
        reject(f"{at}: value not admitted by schema")
    if isinstance(value, str):
        if len(value) < rules.get("minLength", 0):
            reject(f"{at}: string is too short")
        if "maxLength" in rules and len(value) > rules["maxLength"]:
            reject(f"{at}: string is too long")
        if "pattern" in rules and not re.search(rules["pattern"], value):
            reject(f"{at}: pattern mismatch")
    if isinstance(value, int) and not isinstance(value, bool):
        if "minimum" in rules and value < rules["minimum"]:
            reject(f"{at}: integer below minimum")
        if "maximum" in rules and value > rules["maximum"]:
            reject(f"{at}: integer above maximum")
    if isinstance(value, dict):
        missing = set(rules.get("required", [])) - value.keys()
        if missing:
            reject(f"{at}: missing fields {sorted(missing)}")
        if len(value) < rules.get("minProperties", 0):
            reject(f"{at}: too few properties")
        props = rules.get("properties", {})
        for name, item in value.items():
            if "propertyNames" in rules:
                schema_validate(name, rules["propertyNames"], schema, at + ".<property>")
            if name in props:
                schema_validate(item, props[name], schema, at + "." + name)
            elif isinstance(rules.get("additionalProperties"), dict):
                schema_validate(item, rules["additionalProperties"], schema, at + "." + name)
            elif rules.get("additionalProperties") is False:
                reject(f"{at}: unexpected property {name}")
    if isinstance(value, list):
        if len(value) < rules.get("minItems", 0) or len(value) > rules.get("maxItems", float("inf")):
            reject(f"{at}: array bounds violated")
        if rules.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in value}) != len(value):
            reject(f"{at}: duplicate array item")
        if "items" in rules:
            for index, item in enumerate(value):
                schema_validate(item, rules["items"], schema, at + f"[{index}]")


def operation_index(api: dict) -> dict[tuple[str, str], dict]:
    idx = {}
    ids = set()
    for path, methods in api["paths"].items():
        for method, operation in methods.items():
            if method not in HTTP_METHODS:
                continue
            opid = operation["operationId"]
            if opid in ids:
                reject(f"OpenAPI duplicate operationId {opid}")
            ids.add(opid)
            idx[(method.upper(), path)] = operation
    return idx



def _slug(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", str(value)).strip("-").upper()


def _escape_pointer(value: str) -> str:
    return str(value).replace("~", "~0").replace("/", "~1")


def pointer_value(system: dict, pointer: str) -> object:
    if not pointer.startswith("/"):
        reject(f"invalid source pointer {pointer}")
    value = system
    for piece in pointer[1:].split("/"):
        key = piece.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict):
            if key not in value:
                reject(f"missing atomic source target: {pointer}")
            value = value[key]
        elif isinstance(value, list):
            if not key.isdigit() or int(key) >= len(value):
                reject(f"atomic source index invalid: {pointer}")
            value = value[int(key)]
        else:
            reject(f"atomic source pointer traverses a primitive: {pointer}")
    return value


def expected_atomic(system: dict) -> dict[str, dict[str, str]]:
    """Derive every subordinate requirement from actual contract fields and steps.

    A published catalog entry cannot manufacture an ungrounded pointer or drop
    a state/field while claiming the old denominator. Neither this function
    nor the catalog proves implementation; generation needs its own gate.
    """
    expected = {}

    def record(ident: str, pointer: str, cls: str, name: str) -> None:
        if ident in expected:
            reject(f"duplicate derived atomic requirement {ident}")
        pointer_value(system, pointer)
        expected[ident] = {
            "sourcePointer": pointer, "proofClass": cls, "name": name,
        }

    def array(stem: str, pointer: str, ident, label, cls: str) -> None:
        values = pointer_value(system, pointer)
        if not isinstance(values, list):
            reject(f"{pointer} must be an array for atomic coverage")
        for index, value in enumerate(values):
            record(stem + ident(value, index), f"{pointer}/{index}",
                   cls, label(value, index))

    def fields(stem: str, pointer: str, cls: str) -> None:
        value = pointer_value(system, pointer)
        if not isinstance(value, dict):
            reject(f"{pointer} must be an object for atomic coverage")
        for field in value:
            record(stem + _slug(field), f"{pointer}/{_escape_pointer(field)}",
                   cls, f"{cls}: {field}")

    two = lambda x, i: f"{i+1:02d}"
    array("INIT-TRANSITION-", "/initialization/stateMachine",
          two, lambda x, i: f"{x['state']} / {x['action']} -> {x['next']}", "state-machine")
    array("ADMISSION-TRANSITION-", "/capabilitySystem/admissionStateMachine",
          two, lambda x, i: f"{x['from']} / {x['event']} -> {x['to']}", "state-machine")
    array("VAULT-OP-", "/secretStoreFormat/operations",
          lambda x, i: _slug(x["id"]), lambda x, i: f"SecretStore operation {x['id']}", "custody-operation")
    array("SKILL-STATE-", "/skillAndScenarioSystem/lifecycle",
          lambda x, i: _slug(x), lambda x, i: f"Skill lifecycle: {x}", "skill-lifecycle")
    array("PRINCIPAL-", "/ownerAndTenancy/principalTypes",
          lambda x, i: _slug(x), lambda x, i: f"Authorization principal: {x}", "principal-type")
    array("COLLECTION-", "/persistence/logicalCollections",
          lambda x, i: _slug(x), lambda x, i: f"FountainStore collection {x}", "store-schema")
    array("MCP-METHOD-", "/capabilitySystem/mcp/methods",
          lambda x, i: _slug(x), lambda x, i: f"MCP method {x}", "mcp-transport")
    fields("MCP-PROFILE-", "/capabilitySystem/mcp/connectionDiscovery", "connection-discovery")
    fields("OWNER-ADMIN-", "/capabilitySystem/mcp/connectionDiscovery/connectionMessage/ownerAdmin", "owner-admin")
    fields("BUILD-REVIEW-", "/capabilitySystem/mcp/connectionDiscovery/connectionMessage/ownerAdmin/buildReplacement", "build-review")
    fields("BUILD-EXECUTION-", "/capabilitySystem/mcp/connectionDiscovery/connectionMessage/buildExecution", "build-execution")
    fields("CONNECTION-RESULT-", "/capabilitySystem/mcp/connectionDiscovery/connectionMessage/refusalResult", "connection-result")
    fields("CONNECTION-REFUSAL-", "/capabilitySystem/mcp/connectionDiscovery/connectionMessage/refusalResult/codes", "connection-refusal")
    array("HOST-CONTROL-", "/capabilitySystem/hostTransport/control/required",
          lambda x, i: _slug(x), lambda x, i: f"Host signed request field {x}", "host-wire")
    array("HOST-RECEIPT-", "/capabilitySystem/hostTransport/receipts/required",
          lambda x, i: _slug(x), lambda x, i: f"Host terminal receipt field {x}", "host-receipt")
    array("STORE-WAL-", "/persistentStoreFormat/wal/frame/layout",
          two, lambda x, i: f"WAL physical field {x}", "store-wire")
    array("VAULT-AAD-", "/secretStoreFormat/envelope/aad",
          lambda x, i: _slug(x), lambda x, i: f"Vault authenticated data field {x}", "custody-wire")
    array("UI-TAB-", "/frontend/tabs",
          lambda x, i: _slug(x), lambda x, i: f"Frontend tab {x}", "frontend-bind")
    array("ADOPT-STEP-", "/migration/steps",
          two, lambda x, i: f"Optional migration operation {x}", "adoption")
    array("OUTPUT-", "/generation/requiredArtifacts",
          two, lambda x, i: f"Generated deliverable {x}", "generation")
    fields("SKILL-DISTRIBUTION-", "/skillAndScenarioSystem/distribution", "skill-distribution")
    fields("OWNER-POLICY-", "/ownerAndTenancy", "owner-policy")
    fields("AUTHZEN-", "/authorityAndIdentity/authorizationDecision", "authorization-decision")
    fields("MACHINE-RENEWAL-", "/authorityAndIdentity/hosts/machineGrantRenewal", "machine-renewal")
    fields("RUNTIME-DEPLOYMENT-", "/authorityAndIdentity/runtimeDeployment", "runtime-deployment")
    fields("DEPLOYMENT-HANDOFF-", "/authorityAndIdentity/runtimeDeployment/projection", "deployment-handoff")
    fields("DEPLOYMENT-MESSAGE-", "/authorityAndIdentity/runtimeDeployment/projection/messageKinds", "deployment-message")
    fields("BOOTSTRAP-", "/initialization/setupTicket", "bootstrap")
    for field, stem, cls in (
        ("stages", "LEARN-STAGE-", "learning-stage"),
        ("evidence", "LEARN-EVIDENCE-", "learning-evidence"),
        ("refusals", "LEARN-REFUSAL-", "learning-refusal"),
        ("continuousBehavior", "LEARN-CYCLE-", "learning-cycle"),
    ):
        array(stem, "/skillAndScenarioSystem/learningAcceptance/" + field,
              lambda x, i: _slug(x["id"]), lambda x, i: f"{cls}: {x['id']}", cls)
    for field, stem, cls in (
        ("requirements", "CHAT-REQ-", "chat-requirement"),
        ("refusals", "CHAT-REFUSAL-", "chat-refusal"),
    ):
        array(stem, "/reasoningAndConversationSystem/" + field,
              lambda x, i: _slug(x["id"]), lambda x, i: f"{cls}: {x['id']}", cls)
    return expected


def check_atomic_coverage(system: dict, base_ids: set[str]) -> int:
    derived = expected_atomic(system)
    catalog = system["generation"]["requirementCatalog"]
    ids = [row["id"] for row in catalog]
    required_ids = base_ids | set(derived)
    if len(ids) != len(set(ids)) or set(ids) != required_ids:
        reject("coverage catalog mismatch: missing "
               f"{sorted(required_ids - set(ids))}, unexpected {sorted(set(ids) - required_ids)}")
    for row in catalog:
        ident = row["id"]
        if ident in derived:
            for field, expected in derived[ident].items():
                if row.get(field) != expected:
                    reject(f"atomic {ident} {field} drift: {row.get(field)!r}")
        if row.get("mandatory") is not True:
            reject(f"non-mandatory requirement {ident}")
    groups = {}
    for row in derived.values():
        cls = row["proofClass"]
        groups[cls] = groups.get(cls, 0) + 1
    actual = system["coverageBaseline"].get("atomicRequirementGroups")
    if actual != groups:
        reject(f"atomic coverage group mismatch: {actual} != {groups}")
    count = len(catalog)
    if count < 222:
        reject(f"atomic coverage floor lost: {count} < 222")
    for path, recorded in [
        ("coverageBaseline.atomicRequirementCount",
         system["coverageBaseline"].get("atomicRequirementCount")),
        ("generation.requirementGate.expectedRequirementCount",
         system["generation"]["requirementGate"].get("expectedRequirementCount")),
        ("generation.requirementGate.minimumAtomicRequirementCount",
         system["generation"]["requirementGate"].get("minimumAtomicRequirementCount"))
    ]:
        if recorded != count:
            reject(f"{path} differs from derived atomic total {count}")
    classes = system["generation"]["requirementGate"].get("atomicCoverageClasses")
    if set(classes or []) != set(groups) or len(classes) != len(groups):
        reject("atomic coverage class inventory drift")
    receipt = system["generation"]["requirementGate"]["generatorReceipt"]
    if receipt.get("initialStatus") != "INCOMPLETE":
        reject("generation may not start COMPLETE")
    if set(receipt.get("requiredMappingFields", [])) != {
        "requirementID", "sourcePath", "symbol", "sourceSHA256",
        "implementationKind", "refusalPath", "terminalProofWhereApplicable"
    }:
        reject("independent generation coverage receipt is not source-and-refusal bound")
    if "INCOMPLETE" not in receipt.get("resumption", ""):
        reject("generation resumption does not fail closed")
    return count


def check_learning_acceptance(system: dict, api: dict) -> None:
    """Require the learning cycle and its exact existing operation bindings."""
    lesson = system["skillAndScenarioSystem"]["learningAcceptance"]
    if lesson["scenarioId"] != "FCIS-LEARN-01" or lesson["status"] != "SPECIFIED_ONLY":
        reject("learning contract identity or premature acceptance")
    required = {
        "stages": ["baseline", "proposal", "scenario-review", "signed-admission",
                   "fresh-consumption", "independent-improvement"],
        "evidence": ["baseline-run", "learned-draft", "release-chain", "consumption", "next-run"],
        "refusals": ["invalid-evidence", "invalid-promotion", "invalid-consumption",
                     "invalid-improvement", "privacy-or-scope"],
        "continuousBehavior": ['episode-closure', 'default-assessment', 'domain-independence', 'polyphonic-reflection', 'durable-disposition', 'proposal-before-promotion', 'next-attempt-consumption', 'general-acceptance'],
    }
    for field, identities in required.items():
        if [x["id"] for x in lesson[field]] != identities:
            reject(f"learning {field} coverage/order drift")
    operations = ["readOwnerSkill", "readOwnerSkillRelease", "createOwnerSkillDraft",
                  "readOwnerSkillDraft", "reviewOwnerSkillDraft", "admitOwnerSkillRelease"]
    extension = api["x-fcis-learning-acceptance"]
    if (lesson["operationIds"] != operations or extension["operationIds"] != operations
            or extension["scenarioId"] != lesson["scenarioId"]
            or extension["canonicalContract"] != "FCIS-SYSTEM.json#/skillAndScenarioSystem/learningAcceptance"
            or extension["reviewEvidenceKind"] != "scenario-verified"
            or extension["status"] != "specified-only-not-deployed"):
        reject("learning OpenAPI binding or source-only state drift")
    by_id = {op["operationId"]: op for op in operation_index(api).values()}
    for operation in operations:
        if operation not in by_id or by_id[operation].get("security") != [{"ownerPasskeySession": []}]:
            reject(f"learning operation authorization drift: {operation}")
    review = api["components"]["schemas"]["SkillDraftReview"]
    if "scenario-verified" not in review["properties"]["evidenceKind"]["enum"]:
        reject("learning scenario evidence review missing")
    if not any("FCIS-LEARN-01" in x for x in system["acceptance"]["postGenerationTesting"]):
        reject("learning live acceptance omitted from product testing")


def check_owner_chat(system: dict, api: dict) -> None:
    chat = system["reasoningAndConversationSystem"]
    ext = api["x-fcis-owner-chat"]
    policy = chat["policy"]
    if (chat["scenarioId"] != "FCIS-CHAT-01" or chat["status"] != "SPECIFIED_ONLY"
            or ext["status"] != "specified-only-not-deployed"):
        reject("owner chat premature acceptance")
    if (policy["additionalInferenceChargeCeilingMinor"] != 0
            or policy["permittedExternalChargeBasis"] != "included-subscription"
            or policy["noPaidFallback"] is not True
            or any(policy[k] is not False for k in ("workspaceCreditsAllowed",
                   "automaticRechargeAllowed", "ownerBillingMutationAllowed"))
            or policy["unknownEntitlement"] != "refuse-before-transmission"
            or ext["additionalInferenceChargeCeilingMinor"] != 0
            or ext["permittedExternalChargeBasis"] != "included-subscription"
            or ext["noFallback"] is not True):
        reject("subscription-only reasoning policy drift")
    required_collections = ["fcis.conversations", "fcis.messages", "fcis.reasoning-turns"]
    if ([x["id"] for x in chat["collections"]] != required_collections
            or any(x not in system["persistence"]["logicalCollections"] for x in required_collections)
            or list(system["persistence"]["conversationCollections"]) != required_collections):
        reject("owner conversation custody drift")
    required = {
        "requirements": ["owner-history", "subscription-only", "external-mcp",
            "native-adapter", "selection-and-consent", "durable-turn",
            "cross-provider-continuity", "instrument-evidence", "privacy-deletion",
            "owner-ux", "publication-boundary", "domain-composition",
            "domain-grounding", "domain-situation", "domain-context-binding", "voice-experience-delivery"],
        "refusals": ["unknown-or-extra-charge", "unauthorized-context",
            "conflicting-turn", "private-disclosure", "false-history-or-learning",
            "stale-domain-context", "stale-voice-experience"],
    }
    for field, ids in required.items():
        if [x["id"] for x in chat[field]] != ids:
            reject(f"owner chat {field} coverage/order drift")
    operations = ["listOwnerReasoningClients", "listOwnerConversations", "createOwnerConversation",
        "readOwnerConversation", "updateOwnerConversation", "deleteOwnerConversation",
        "listOwnerConversationMessages", "appendOwnerMessage", "startOwnerReasoningTurn",
        "readOwnerReasoningTurn", "cancelOwnerReasoningTurn",
        "readOwnerVoiceComposition", "arrangeOwnerVoices", "decideOwnerVoiceAdmission"]
    if (chat["operationIds"] != operations or ext["operationIds"] != operations
            or ext["canonicalContract"] != "FCIS-SYSTEM.json#/reasoningAndConversationSystem"):
        reject("owner chat operation binding drift")
    by_id = {op["operationId"]: (method, op) for (method, _), op in operation_index(api).items()}
    for name in operations:
        if name not in by_id:
            reject("owner chat operation missing: " + name)
        method, op = by_id[name]
        if op.get("security") != [{"ownerPasskeySession": []}]:
            reject("owner chat operation authorization drift: " + name)
        if op.get("x-fcis-go-target-state") != "specified-only-not-deployed":
            reject("owner chat operation premature acceptance")
        for response in op["responses"].values():
            if response["headers"]["Cache-Control"]["schema"]["const"] != "no-store":
                reject("owner chat private caching drift")
        if method != "GET":
            headers = {p["name"]: p for p in op["parameters"] if p["in"] == "header"}
            if (not headers["Origin"]["required"] or not headers["X-Fountain-Owner-Intent"]["required"]
                    or headers["X-Fountain-Owner-Intent"]["schema"]["const"] != op["x-fcis-owner-intent"]):
                reject("owner chat mutation intent drift")
    start = api["components"]["schemas"]["OwnerReasoningTurnCreate"]
    for name, value in (("subscriptionOnly", True), ("additionalInferenceChargeCeilingMinor", 0),
                        ("disclosureConsent", True)):
        if name not in start["required"] or start["properties"][name]["const"] != value:
            reject("owner chat send boundary drift: " + name)
    if not {"contextMessageIds", "skillReleaseIds"}.issubset(start["required"]):
        reject("owner chat exact context binding drift")
    check_situated_context(system, api)
    check_voice_experience_context(system, api)
    if not any("FCIS-CHAT-01" in x for x in system["acceptance"]["postGenerationTesting"]):
        reject("owner chat acceptance omitted")



def check_voice_experience_context(system: dict, api: dict) -> None:
    # Source contract consistency only. Never assert a runtime or grant.
    x = api["x-fcis-owner-chat"]["voiceExperienceContext"]
    required = {
        "scenarioId": "FCIS-REFRAME-VOICE-UNCERTAINTY-01-DELIVERY",
        "status": "specified-only-not-deployed",
        "ownerOperation": "decideOwnerVoiceAdmission",
        "instrument": "fountaincoach.voice@0.1.0",
        "operation": "voice.read", "operationVersion": "0.1.0",
        "invokeTopic": "reframe/capability.invoke", "eventTopic": "reframe/capability.event",
        "hostArgument": "experienceContextSHA256", "hostResult": "experienceContext",
        "newOperations": [], "newExternalTools": [], "newScopes": [], "newCollections": [],
    }
    if any(x.get(k) != v for k, v in required.items()):
        reject("Voice experience authority or transport drift")
    schemas = api["components"]["schemas"]
    admission = schemas["OwnerVoiceAdmissionDecision"]
    if (admission["properties"]["experienceContext"] != {"$ref": "#/components/schemas/OwnerVoiceExperienceDecision"}
            or "experienceContext" in admission["required"]):
        reject("experience disclosure must be a distinct optional owner decision")
    guard = admission["allOf"][0]["then"]
    if (guard["properties"]["revoke"] != {"const": False}
            or guard["properties"]["contentExchange"] != {"const": True}
            or guard["properties"]["operations"]["contains"] != {"const": "voice.read"}
            or "contentExchange" not in guard["required"]):
        reject("experience disclosure lacks existing read/text consent boundary")
    op = api["paths"]["/oauth/owner/conversations/{conversationId}/voices/admissions"]["post"]
    if (op["operationId"] != x["ownerOperation"]
            or op["responses"]["200"]["content"]["application/json"]["schema"] != x["reviewSchema"]
            or op["responses"]["201"]["content"]["application/json"]["schema"] != {"$ref": "#/components/schemas/OwnerConversationReceipt"}):
        reject("experience review or original admission receipt drift")
    packet = schemas["VoiceExperiencePacket"]
    if set(packet["properties"]) != {"schemaVersion", "compositionId", "voiceId", "contextSHA256", "evaluatedAt", "impulse", "memories", "ledgers", "evidenceBindingSHA256"}:
        reject("experience packet exposes unexpected fields")
    note = schemas["VoiceExperienceAssessment"]
    if (set(note["properties"]) != {"id", "state", "detail", "want"}
            or note["properties"]["state"]["enum"] != ["settled", "ambiguity", "thin", "failure"]
            or note["allOf"][0]["else"]["required"] != ["want"]
            or note["allOf"][0]["then"]["not"]["required"] != ["want"]
            or schemas["VoiceExperienceWant"]["properties"]["answerer"]["enum"] != ["manuscript", "strongerReasoning", "externalSource", "writer"]):
        reject("experience uncertainty semantics drift")
    for name in ("VoiceExperiencePacket", "VoiceExperienceAssessment", "VoiceExperienceLedger", "VoiceExperienceWant", "VoiceExperienceMemoryRef", "VoiceExperienceDelivery"):
        if schemas[name]["additionalProperties"] is not False:
            reject("experience packet permits undeclared fields: " + name)
    scenario = load(ROOT / "scenarios/fcis-voice-experience-context-v1.json")
    if scenario["scenarioId"] != x["scenarioId"] or scenario["state"] != x["status"] or scenario["runtimeProjection"] != "not-implemented":
        reject("experience source scenario prematurely claims implementation")
    vector = scenario["referenceVector"]
    packet_value = vector["delivery"]["packet"]
    payload = json.dumps(packet_value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    actual = hashlib.sha256(payload).hexdigest()
    if (actual != vector["canonicalPacketSHA256"] or actual != vector["delivery"]["experienceContextSHA256"]
            or actual != vector["reviewResponse"]["experienceContextSHA256"]
            or actual != vector["approvalRequest"]["experienceContext"]["expectedExperienceContextSHA256"]
            or packet_value != vector["reviewResponse"]["packet"]):
        reject("experience canonical digest vector drift")
    refs = [packet_value["impulse"], *packet_value["memories"]]
    content = vector["reviewResponse"]["content"]
    if len(refs) != len(content) or any(r["id"] != c["id"] or r["sha256"] != c["sha256"] or c["sha256"] != hashlib.sha256(c["text"].encode("utf-8")).hexdigest() for r, c in zip(refs, content)):
        reject("experience exact selected text vector drift")
    if not any("FCIS-REFRAME-VOICE-UNCERTAINTY-01-DELIVERY" in v for v in system["acceptance"]["postGenerationTesting"]):
        reject("experience delivery acceptance omitted")


def check_situated_context(system: dict, api: dict) -> None:
    schemas = api["components"]["schemas"]
    start = schemas["OwnerReasoningTurnCreate"]
    turn = schemas["OwnerReasoningTurn"]
    binding = schemas["OwnerDomainContextBinding"]
    context = schemas["OwnerSituatedContext"]
    ref = schemas["OwnerDomainResourceRef"]
    sha = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
    if ("situatedContext" in start["required"]
            or start["properties"].get("situatedContext") != {"$ref": "#/components/schemas/OwnerSituatedContext"}
            or "domainContextBinding" in turn["required"]
            or turn["properties"].get("domainContextBinding") != {"$ref": "#/components/schemas/OwnerDomainContextBinding"}):
        reject("situated context must be optional on existing turn contract")
    if (set(context["required"]) != {"domain", "grounding", "situation", "expectedContextSHA256"}
            or context["properties"]["expectedContextSHA256"].get("pattern") != sha["pattern"]
            or set(ref["required"]) != {"id", "revision", "sourceSHA256"}
            or ref["properties"]["sourceSHA256"] != sha
            or any(x.get("additionalProperties") is not False for x in (binding, context, ref))):
        reject("situated exact source and consent binding drift")
    situation = context["properties"]["situation"]
    if (set(situation["required"]) != {"arrangementId", "wiringState", "selectedObjects"}
            or situation.get("additionalProperties") is not False
            or set(situation["properties"]["wiringState"]["enum"]) != {"not-applicable", "unwired", "wired"}):
        reject("situated empty and unwired context drift")
    if (set(binding["required"]) != {"domain", "grounding", "contextSHA256"}
            or set(binding["properties"]) != set(binding["required"])
            or binding["properties"]["contextSHA256"].get("pattern") != sha["pattern"]
            or "situatedContext" in turn["properties"]):
        reject("Situation must not persist as a turn artifact")
    refusal = {"domain_unavailable", "grounding_unconfirmed", "situation_stale", "context_conflict"}
    if (not refusal.issubset(schemas["OwnerConversationError"]["properties"]["error"]["enum"])
            or not refusal.issubset(turn["properties"]["reason"]["anyOf"][0]["enum"])):
        reject("situated refusal coverage drift")
    ext = api["x-fcis-owner-chat"]["situatedReasoning"]
    if (ext["newOperations"] != [] or ext["status"] != "specified-only-not-deployed"
            or ext["canonicalContract"] != "FCIS-SYSTEM.json#/reasoningAndConversationSystem"
            or not any("situated Reframe" in x for x in system["acceptance"]["postGenerationTesting"])):
        reject("situated scope or acceptance drift")

def check_authzen(system: dict, api: dict) -> None:
    profile = api["x-fcis-authzen"]
    if profile != system["authorityAndIdentity"]["authorizationDecision"]:
        reject("AuthZEN profile drift")
    if (profile["normativeSource"] != "https://openid.net/specs/authorization-api-1_0-final.html"
            or profile["externalConnectionScope"] != "fcis.connect"
            or profile["defaultCapabilities"] != [] or profile["denyStatus"] != 200
            or not profile["requireCurrentPolicy"] or not profile["noConformanceClaim"]
            or profile["status"] != "specified-only-not-deployed"
            or profile["unknownFields"] != "ignore"):
        reject("AuthZEN authority or acceptance drift")
    pep = profile.get("pepOAuth", {})
    if (pep.get("scope") != "authzen.evaluate" or pep.get("externalBridgeScope") is not False
            or pep.get("ownerConsent") is not True):
        reject("AuthZEN separate PEP authorization drift")
    op = api["paths"]["/access/v1/evaluation"]["post"]
    if not op["security"] or set(op["responses"]) != {"200", "400", "401", "403", "500"}:
        reject("AuthZEN protected evaluation or status drift")
    if op["requestBody"]["content"]["application/json"]["schema"] != {"$ref": "#/components/schemas/AuthZENEvaluationRequest"}:
        reject("AuthZEN request wire drift")
    schemas = api["components"]["schemas"]
    for name, keys in {
        "AuthZENSubject": {"type", "id"}, "AuthZENResource": {"type", "id"},
        "AuthZENAction": {"name"}, "AuthZENEvaluationRequest": {"subject", "resource", "action"},
        "AuthZENDecision": {"decision"}, "AuthZENMetadata": {"policy_decision_point", "access_evaluation_endpoint"},
    }.items():
        if set(schemas[name]["required"]) != keys or schemas[name]["additionalProperties"] is not True:
            reject("AuthZEN required/extension wire drift: " + name)
    if schemas["AuthZENDecision"]["properties"]["decision"] != {"type": "boolean"}:
        reject("AuthZEN decision must be boolean")
    meta = api["paths"]["/.well-known/authzen-configuration"]["get"]
    if meta["security"] != [] or set(schemas["AuthZENMetadata"]["properties"]) != set(schemas["AuthZENMetadata"]["required"]):
        reject("AuthZEN metadata exposure drift")
    for name in profile["notAdvertised"]:
        if name in schemas["AuthZENMetadata"]["properties"]:
            reject("AuthZEN unsupported feature advertised")


def check_connection_discovery(system: dict, api: dict) -> None:
    profile = api["paths"]["/mcp"]["post"]["x-fcis-connect"]
    keys = ("resourceMetadataPath", "advertisedResourceScopes", "authenticationChallengeScope", "schemaDiscovery", "legacyScopeTransition", "connectionMessage")
    if system["capabilitySystem"]["mcp"]["connectionDiscovery"] != {k: profile[k] for k in keys}:
        reject("FCIS connection discovery profile drift")
    if profile["advertisedResourceScopes"] != ["fcis.connect"] or profile["authenticationChallengeScope"] != "fcis.connect":
        reject("FCIS bridge scope negotiation drift")
    discovery = profile["schemaDiscovery"]
    if (discovery["stableDefinitions"] != ["fcis.connect"]
            or discovery["requiresValidConnection"] is not True or discovery["requiresCapabilityGrant"] is not False
            or discovery["privateBindings"] is not False or discovery["executionAuthority"] is not False):
        reject("FCIS schema discovery authority drift")
    message = profile["connectionMessage"]
    if (message["name"] != "fcis.connect" or message["inputSchema"]["additionalProperties"] is not False
            or message["securitySchemes"] != [{"type": "oauth2", "scopes": ["fcis.connect"]}]
            or message["directInstrumentCalls"] is not False or message["legacyBearerCalls"] is not False
            or message["currentPolicyAtDispatchAndEffect"] is not True or message["acknowledgeWithoutEffect"] is not True
            or message["inputSchema"]["required"] != ["kind"]
            or set(message["inputSchema"]["properties"]["kind"]["enum"]) != set(message["fieldsByKind"])
            or discovery["otherDefinitions"] != "never externally exposed on /mcp"):
        reject("FCIS single callable connection boundary drift")
    build = message["buildExecution"]
    props = message["inputSchema"]["properties"]
    if (build["operation"] != "workstation.go.verify"
            or build["instrument"] != "fountaincoach.go-build@0.1.0"
            or build["status"] != "specified-only-not-deployed"
            or message["fieldsByKind"]["workstation.go.verify"] != {
                "required": ["action", "workflow", "sourceRevision", "correlationID", "idempotencyKey"],
                "optional": ["async"]}
            or props["action"] != {"type": "string", "enum": ["execute", "status"]}
            or props["workflow"]["enum"] != ["fcis.verify", "estatepublisher.verify"]
            or props["sourceRevision"]["pattern"] != "^[0-9a-f]{40}$"
            or props["async"]["type"] != "boolean" or props["async"]["default"] is not False
            or "Reuse callGoBuild" not in build["dispatch"]
            or "current-client" not in build["dispatch"]
            or "never redispatch" not in build["result"]
            or "Uncertain-effect" not in build["refusal"]):
        reject("FCIS single-connection Build invocation boundary drift")
    refusal = message["refusalResult"]
    schema = api["components"]["schemas"]["FCISConnectionRefusal"]
    codes = refusal["codes"]
    expected = {"capability_refused", "skill_revision_conflict", "skill_unavailable",
                "capability_not_admitted", "admin_policy_conflict", "admin_idempotency_conflict",
                "admin_request_not_found", "admin_request_capacity", "deployment_not_found",
                "deployment_conflict", "deployment_receipt_pending", "deployment_refused",
                "build_request_not_current", "build_execution_unavailable"}
    if (refusal["scenarioId"] != "FCIS-CONNECTION-RESULT-01"
            or refusal["schema"] != "#/components/schemas/FCISConnectionRefusal"
            or set(codes) != expected or schema["additionalProperties"] is not False
            or set(schema["required"]) != {"outcome", "code", "message", "nextAction"}
            or schema["properties"]["outcome"]["const"] != "refused"
            or set(schema["properties"]["code"]["enum"]) != expected
            or set(schema["properties"]["nextAction"]["enum"]) != {v["nextAction"] for v in codes.values()}
            or any(set(v) != {"message", "nextAction"} or not v["message"] or len(v["message"]) > 256 for v in codes.values())
            or "HTTP 200" not in refusal["transport"]
            or "revoked bearer" not in refusal["protocolBoundary"]
            or "uncertain-effect" not in refusal["protocolBoundary"]
            or "Recheck the base connection" not in refusal["authority"]
            or "input descriptor" not in refusal["compatibility"]):
        reject("FCIS connection refusal contract drift")
    migration = profile["legacyScopeTransition"]
    if (migration["requestedPair"] != ["host.describe", "workstation.go.verify"]
            or migration["onlyWhenNoLongerGrantable"] is not True or migration["resource"] != "/mcp"
            or migration["offeredScope"] != "fcis.connect" or migration["explicitOwnerConsent"] is not True
            or migration["actualTokenScopeReturned"] is not True or migration["transferCapabilities"] is not False
            or migration["unknownScopeFallback"] is not False):
        reject("FCIS stale-scope transition drift")
    op = api["paths"][profile["resourceMetadataPath"]]["get"]
    if op["operationId"] != "discoverMCPConnectionResource" or op["security"] != []:
        reject("FCIS resource-specific metadata drift")


def check_owner_admin(system: dict, api: dict) -> None:
    message = api["paths"]["/mcp"]["post"]["x-fcis-connect"]["connectionMessage"]
    profile = message["ownerAdmin"]
    if profile != system["capabilitySystem"]["mcp"]["connectionDiscovery"]["connectionMessage"]["ownerAdmin"]:
        reject("owner-admin source projection drift")
    kinds = {"connect", "host.describe", "skills.inventory", "skills.read-active",
             "owner.admin.inspect", "owner.admin.request", "owner.admin.status",
             "deployment.prepare", "deployment.inspect", "deployment.receipt", "workstation.go.verify"}
    fields = message["fieldsByKind"]
    props = message["inputSchema"]["properties"]
    if set(fields) != kinds or set(props["kind"]["enum"]) != kinds:
        reject("owner-admin closed message inventory drift")
    required = {"adminOperation", "expectedPolicyRevision", "reason", "idempotencyKey"}
    if (fields["owner.admin.inspect"] != {"required": [], "optional": []}
            or fields["owner.admin.status"] != {"required": ["requestId"], "optional": []}
            or set(fields["owner.admin.request"]["required"]) != required
            or set(fields["owner.admin.request"]["optional"]) != {"capabilityScopes", "expectedAdmissionRevision", "expectedAdmissionSHA256", "buildManifest"}
            or fields["owner.admin.request"].get("variants") != {
                "connection.policy.update":{"required":["capabilityScopes"],"forbidden":["expectedAdmissionRevision","expectedAdmissionSHA256","buildManifest"]},
                "build.admission.replace":{"required":["expectedAdmissionRevision","expectedAdmissionSHA256","buildManifest"],"forbidden":["capabilityScopes"]}}
            or set(props["adminOperation"].get("enum", [])) != {"connection.policy.update","build.admission.replace"}
            or set(props) != {"kind", "correlationID", "idempotencyKey", "limit", "cursor",
                              "skillName", "releaseId", "adminOperation", "expectedPolicyRevision",
                              "capabilityScopes", "reason", "requestId", "mode", "deploymentId", "expectedAdmissionRevision", "expectedAdmissionSHA256", "buildManifest",
                              "action", "workflow", "sourceRevision", "async"}):
        reject("owner-admin request must not carry caller authority or arbitrary operation")
    if (profile["status"] != "specified-only-not-deployed"
            or profile["scenarioId"] != "FCIS-OWNER-ADMIN-01"
            or profile["operation"] != "connection.policy.update"
            or "15 minutes" not in profile["lifecycle"]
            or "RFC 8785" not in profile["requestIdentity"]
            or "same Store transaction" not in profile["atomicity"]
            or "request alone" not in profile["request"].lower()
            or "no grant or execution effect" not in profile["request"]
            or "never authorize" not in profile["ownerAuthority"]
            or "fcis.owner-admin-requests" not in system["persistence"]["logicalCollections"]):
        reject("owner-admin authority, lifecycle or durable custody drift")
    if profile["resultsByKind"] != {"owner.admin.inspect": "OwnerAdminConnectionSnapshot",
            "owner.admin.request": "OwnerAdminRequestState", "owner.admin.status": "OwnerAdminRequestState"}:
        reject("owner-admin typed result drift")
    base = "/oauth/owner/admin/requests/{requestId}"
    for path, method, opid in ((base, "get", "readOwnerAdminRequest"),
                              (base + "/decision", "post", "decideOwnerAdminRequest")):
        op = api["paths"][path][method]
        if op["security"] != [{"ownerPasskeySession": []}] or op["operationId"] != opid:
            reject("owner-admin decision requires Golden Key owner session")
        if any(r.get("headers", {}).get("Cache-Control", {}).get("schema") != {"const": "no-store"}
               for r in op["responses"].values()):
            reject("owner-admin response caching forbidden")
    decision = api["paths"][base + "/decision"]["post"]
    headers = {x["name"]: x for x in decision["parameters"] if x["in"] == "header"}
    if (set(headers) != {"Origin", "X-Fountain-Owner-Intent"}
            or not all(x["required"] for x in headers.values())
            or headers["X-Fountain-Owner-Intent"]["schema"] != {"const": "fountaincoach/authorization.admin-decision"}
            or decision["requestBody"]["content"]["application/json"]["schema"] != {"$ref": "#/components/schemas/OwnerAdminDecisionInput"}):
        reject("owner-admin exact owner decision fence drift")
    schemas = api["components"]["schemas"]
    for name in ("OwnerAdminConnectionSnapshot", "OwnerAdminRequest", "OwnerAdminRequestState", "OwnerAdminDecisionInput"):
        schema = schemas[name]
        optional={"OwnerAdminRequest":{"buildReplacement"},"OwnerAdminRequestState":{"applicationReceiptId"}}.get(name,set())
        if schema["additionalProperties"] is not False or set(schema["required"]) != set(schema["properties"])-optional:
            reject("owner-admin typed closed schema drift: " + name)
    rule=profile["buildReplacement"]
    if rule["status"]!="specified-only-not-deployed" or rule["operation"]!="build.admission.replace" or any(
        part not in rule[key] for key,parts in {
            "scope":["expired, non-revoked","estatepublisher.verify","no arbitrary workflow"],
            "review":["Golden Key","Approval records decision only","unchanged connection policy"],
            "application":["offline pinned owner signer","decision receipt","Atomic native issuer admission"],
            "result":["not Host installation/routing","client grant"]}.items() for part in parts):
        reject("Build replacement owner authority drift")
    if schemas["OwnerAdminRequest"]["properties"].get("buildReplacement")!={"$ref":"#/components/schemas/OwnerAdminBuildReplacement"}:
        reject("Build replacement review projection drift")
    br=schemas["OwnerAdminBuildReplacement"]
    if br["additionalProperties"] is not False or set(br["required"])!=set(br["properties"]) or set(br["properties"])!={"previousRevision","previousManifestSHA256","previousSourceRevision","previousWorkerSHA256","previousExpiresAt","nextManifest","nextManifestSHA256"}:
        reject("Build replacement closed review fields drift")
    inp = schemas["OwnerAdminDecisionInput"]["properties"]
    if (set(inp) != {"requestSHA256", "decision", "idempotencyKey", "confirm"}
            or inp["confirm"] != {"const": True}
            or set(inp["decision"]["enum"]) != {"approve", "decline"}
            or inp["requestSHA256"]["pattern"] != "^[0-9a-f]{64}$"):
        reject("owner-admin explicit digest-bound approve/decline required")
    state = schemas["OwnerAdminRequestState"]["properties"]
    if set(state["state"]["enum"]) != {"pending", "approved", "declined", "expired", "stale"}:
        reject("owner-admin request state drift")
    if state["request"] != {"$ref": "#/components/schemas/OwnerAdminRequest"}:
        reject("owner-admin immutable request binding drift")


def check_machine_renewal(system: dict, api: dict) -> None:
    """The existing renewal route cannot mint owner authority or execute work."""
    op = api["paths"]["/oauth/host/grants/renew"]["post"]
    p = op["x-fcis-machine-renewal"]
    if p != system["authorityAndIdentity"]["hosts"]["machineGrantRenewal"]:
        reject("machine renewal profile drift")
    if (p["scenarioId"] != "FCIS-MACHINE-RENEWAL-01"
            or p["status"] != "specified-only-not-deployed"
            or p["operationId"] != op["operationId"] or op["operationId"] != "renewMachineGrant"
            or p["maximumLeaseMilliseconds"] != 86400000
            or p["proofFreshnessMilliseconds"] != 30000
            or op["security"] != [] or op["x-fcis-machine-signed-body"] is not True
            or "Origin, Cookie and Authorization MUST be absent" not in op["requestBody"]["description"]):
        reject("machine renewal authority or route drift")
    if ("maximum 30 days" not in p["ownerCeiling"]
            or "24-hour default" not in p["ownerCeiling"]
            or "explicitly selected" not in p["ownerCeiling"]
            or "Both the existing lease and signed owner ceiling must remain unexpired" not in p["authority"]
            or "No caller-selected scope" not in p["authority"]
            or "strictly later expiry" not in p["transition"]
            or "Never change the signed policy or release" not in p["transition"]
            or "one transaction" not in p["atomicity"]
            or "with no new lease effect" not in p["replay"]
            or "current and unexpired" not in p["replay"]
            or "atomically" not in p["hostImport"]
            or "rather than an old static systemd timestamp" not in p["supervision"]
            or "must not renew or create them implicitly" not in p["independentInstruments"]):
        reject("machine renewal owner ceiling, replay or atomicity drift")
    req_fields = ["fountain-host-grant-renew/1", "exact configured HTTPS issuer origin",
                  "targetID", "canonical standard padded base64 nonce (32 bytes)",
                  "signedAtMilliseconds as canonical decimal integer", "previousAdmissionSHA256"]
    receipt_fields = ["fountain-host-grant-renewal-receipt/1", "exact configured HTTPS issuer origin",
                      "targetID", "receiptID", "requestSHA256", "previousAdmissionSHA256",
                      "policySHA256", "releaseSHA256", "admissionSHA256",
                      "expiresAtMilliseconds as canonical decimal integer"]
    if (p["requestTranscript"]["fields"] != req_fields
            or p["receiptTranscript"]["fields"] != receipt_fields
            or "Ed25519 using the existing enrolled machine key" not in p["requestTranscript"]["signature"]
            or "Ed25519 using the existing pinned issuer FCIS peer key" not in p["receiptTranscript"]["signature"]
            or "RFC 8785" not in p["requestTranscript"]["digest"]
            or "RFC 8785" not in p["receiptTranscript"]["signature"]
            or any("one final LF" not in p[k]["encoding"] for k in ("requestTranscript", "receiptTranscript"))):
        reject("machine renewal signed transcript drift")
    if (op["requestBody"]["content"]["application/json"]["schema"] != {"$ref": "#/components/schemas/MachineGrantRenewalRequest"}
            or op["responses"]["200"]["content"]["application/json"]["schema"] != {"$ref": "#/components/schemas/MachineGrantRenewalReceipt"}
            or set(op["responses"]) != {"200", "400", "401", "403", "404", "409", "410", "429", "503"}
            or any(r.get("headers", {}).get("Cache-Control", {}).get("schema") != {"const": "no-store"} for r in op["responses"].values())):
        reject("machine renewal typed request/receipt/refusal drift")
    schemas = api["components"]["schemas"]
    req = schemas["MachineGrantRenewalRequest"]
    out = schemas["MachineGrantRenewalReceipt"]
    evidence = out["properties"]["evidence"]
    for schema, keys in (
        (req, {"targetID", "nonce", "signedAtMilliseconds", "previousAdmissionSHA256", "signature"}),
        (out, {"targetID", "state", "expiresAtMilliseconds", "evidence"}),
        (evidence, {"receiptID", "requestSHA256", "previousAdmissionSHA256", "policySHA256",
                    "releaseSHA256", "admissionSHA256", "admission", "issuerSignature"}),
    ):
        if schema["additionalProperties"] is not False or set(schema["required"]) != keys or set(schema["properties"]) != keys:
            reject("machine renewal closed wire schema drift")
    r = req["properties"]
    e = evidence["properties"]
    if (r["targetID"] != {"$ref": "#/components/schemas/HostTargetID"}
            or out["properties"]["targetID"] != r["targetID"]
            or r["nonce"]["pattern"] != "^[A-Za-z0-9+/]{43}=$"
            or r["signature"]["pattern"] != "^[A-Za-z0-9+/]{86}==$"
            or e["issuerSignature"]["pattern"] != r["signature"]["pattern"]
            or e["receiptID"]["pattern"] != "^machine-renewal-[0-9a-f]{64}$"
            or any(x.get("pattern") != "^[0-9a-f]{64}$" for x in
                   [r["previousAdmissionSHA256"]] + [v for k, v in e.items() if k.endswith("SHA256")])
            or e["admission"] != {"$ref": "#/components/schemas/MachineAdmissionReceipt"}
            or out["properties"]["state"] != {"const": "renewed-not-routed"}):
        reject("machine renewal binding or signature schema drift")
    if not any("FCIS-MACHINE-RENEWAL-01" in x for x in system["acceptance"]["postGenerationTesting"]):
        reject("machine renewal acceptance missing")


def check_runtime_deployment(system: dict, api: dict) -> None:
    """Signed, bounded, restart-independent deployment is a distinct owner lifecycle."""
    p = api["x-fcis-runtime-deployment"]
    if p != system["authorityAndIdentity"]["runtimeDeployment"]:
        reject("runtime deployment profile drift")
    if p["scenarioId"] != "FCIS-DEPLOYMENT-01" or p["status"] != "specified-only-not-deployed":
        reject("runtime deployment authority or source-only status drift")
    base = "/oauth/owner/deployments"
    ident = base + "/{deploymentId}"
    expected = [
        (base, "post", "prepareRuntimeDeployment", "RuntimeDeploymentPrepareInput", "RuntimeDeploymentState", "201", "prepare"),
        (ident, "get", "readRuntimeDeployment", None, "RuntimeDeploymentState", "200", None),
        (ident + "/decision", "post", "decideRuntimeDeployment", "RuntimeDeploymentDecisionInput", "RuntimeDeploymentState", "200", "decision"),
        (ident + "/activate", "post", "activateRuntimeDeployment", "RuntimeDeploymentActivateInput", "RuntimeDeploymentState", "202", "activate"),
        (ident + "/receipt", "get", "readRuntimeDeploymentReceipt", None, "RuntimeDeploymentReceipt", "200", None),
    ]
    if p["operationIds"] != [x[2] for x in expected]:
        reject("runtime deployment operation inventory drift")
    for path, method, opid, body, out, success, intent in expected:
        op = api["paths"][path][method]
        if (op["operationId"] != opid or op["security"] != [{"ownerPasskeySession": []}]
                or op["x-fcis-go-target-state"] != "specified-only-not-deployed"
                or set(op["responses"]) != {success, "400", "401", "403", "404", "409", "410", "429", "503"}
                or any(r["headers"]["Cache-Control"]["schema"] != {"const": "no-store"} for r in op["responses"].values())
                or op["responses"][success]["content"]["application/json"]["schema"] != {"$ref": "#/components/schemas/" + out}):
            reject("runtime deployment owner route or receipt drift")
        if body and op["requestBody"]["content"]["application/json"]["schema"] != {"$ref": "#/components/schemas/" + body}:
            reject("runtime deployment request drift")
        if intent:
            headers = {x["name"]: x for x in op["parameters"] if x["in"] == "header"}
            if set(headers) != {"Origin", "X-Fountain-Owner-Intent"} or not all(x["required"] for x in headers.values()) or headers["X-Fountain-Owner-Intent"]["schema"] != {"const": "fountaincoach/deployment." + intent}:
                reject("runtime deployment mutation intent drift")
    schemas = api["components"]["schemas"]
    for name in ("RuntimeDeploymentPrepareInput", "RuntimeDeploymentArtifact", "RuntimeDeploymentStoreAnchor", "RuntimeDeploymentManifest", "RuntimeDeploymentDecisionInput", "RuntimeDeploymentActivateInput", "RuntimeDeploymentState", "RuntimeDeploymentEvidence", "RuntimeDeploymentReceipt"):
        schema = schemas[name]
        if schema["additionalProperties"] is not False or set(schema["required"]) != set(schema["properties"]):
            reject("runtime deployment closed schema drift")
    manifest = schemas["RuntimeDeploymentManifest"]["properties"]
    if set(manifest) != {"kind","deploymentId","mode","issuerOrigin","targetId","ownerId","releaseId","gitRevision","moduleTree","canonicalContractRevision","privateOpenAPISHA256","artifacts","predecessorReleaseId","predecessorBinarySHA256","rollbackBinarySHA256","executorSHA256","unitSHA256","trustSHA256","providerRootSHA256","edgeConfigurationSHA256","store","createdAt","expiresAt"}:
        reject("runtime deployment immutable manifest binding drift")
    if schemas["RuntimeDeploymentDecisionInput"]["properties"]["confirm"] != {"const": True} or not schemas["RuntimeDeploymentDecisionInput"].get("allOf"):
        reject("runtime deployment explicit decision/signature drift")
    phases = p["transitions"]
    terminal = {"verified", "rolled-back", "failed-closed", "declined", "expired"}
    if (set(phases) != set(schemas["RuntimeDeploymentState"]["properties"]["phase"]["enum"])
            or {k for k, v in phases.items() if not v} != terminal
            or phases["prepared"] != ["authorized", "declined", "expired"]
            or phases["authorized"] != ["queued", "expired"]
            or any(x not in phases for v in phases.values() for x in v)
            or "verified" in phases["queued"]):
        reject("runtime deployment transition or terminal drift")
    projection = p["projection"]
    if (projection["externalTool"] != "fcis.connect" or projection["externalScope"] != "fcis.connect"
            or projection["status"] != "specified-only-not-deployed"
            or set(projection["messageKinds"]) != {"deployment.prepare", "deployment.inspect", "deployment.receipt"}
            or "No current connection policy changes" not in projection["boundary"]):
        reject("runtime deployment projection authority drift")
    message = api["paths"]["/mcp"]["post"]["x-fcis-connect"]["connectionMessage"]
    if message["deploymentHandoff"] != projection:
        reject("deployment handoff projection mismatch")
    expected_fields = {"deployment.prepare": {"mode", "releaseId", "reason", "idempotencyKey"},
                       "deployment.inspect": {"deploymentId"}, "deployment.receipt": {"deploymentId"}}
    for kind, fields in expected_fields.items():
        entry = projection["messageKinds"][kind]
        target = "RuntimeDeploymentReceipt" if kind == "deployment.receipt" else "RuntimeDeploymentReview"
        if (entry["capability"] != kind
                or entry["resultSchema"] != {"$ref": "#/components/schemas/" + target}
                or set(entry["inputSchema"]["required"]) != fields
                or set(entry["inputSchema"]["properties"]) != fields
                or entry["inputSchema"]["additionalProperties"] is not False
                or set(message["fieldsByKind"][kind]["required"]) != fields
                or message["fieldsByKind"][kind]["optional"]
                or any(entry["inputSchema"]["properties"][f] != message["inputSchema"]["properties"][f] for f in fields)):
            reject("deployment handoff closed message drift")
    review = schemas["RuntimeDeploymentReview"]
    if (message["inputSchema"]["properties"]["mode"].get("const") != "activate"
            or set(review["properties"]) != {"deployment", "reviewUrl"}
            or set(review["required"]) != set(review["properties"])
            or review["additionalProperties"] is not False
            or review["properties"]["deployment"] != {"$ref": "#/components/schemas/RuntimeDeploymentState"}
            or "conn-v1-" not in projection["binding"]
            or "No synthetic deployment" not in projection["handoff"]
            or "no decision, activation or rollback authority" not in projection["boundary"]):
        reject("deployment handoff authority or review link drift")
    for field, required in {
        "authority": ["Golden Key", "AuthZEN", "existing release signature", "No new credential"],
        "manifest": ["RFC 8785", "fcis-go-service-release", "fountain-owner", "never a caller-supplied path"],
        "stateFence": ["exact committed WAL prefix", "Only one deployment"],
        "executor": ["no public listener", "single-writer fencing", "candidate and predecessor"],
        "custody": ["native Store writer", "not a second grant authority", "never claim a FountainStore receipt before import"],
        "rollback": ["without rewinding", "revoked authority", "failed-closed"],
        "acceptance": ["Two successive immutable issuer releases", "crash at each transition"],
    }.items():
        if any(fragment not in p[field] for fragment in required):
            reject("runtime deployment invariant drift: " + field)
    if "fcis.deployments" not in system["persistence"]["logicalCollections"] or not any("FCIS-DEPLOYMENT-01" in x for x in system["acceptance"]["postGenerationTesting"]):
        reject("runtime deployment custody or acceptance missing")



def check_platform_manifest(manifest: dict, schema: dict) -> None:
    schema_validate(manifest, schema, schema)
    files = manifest["files"]
    safe = re.compile(schema["properties"]["entrypoint"]["pattern"])
    proof = manifest["trustProof"]["path"]
    if any(not safe.fullmatch(path) for path in files):
        reject("platform manifest unsafe payload path")
    if "manifest.json" in files or proof == "manifest.json" or proof in files:
        reject("platform manifest self-reference or proof collision")
    references = [manifest["entrypoint"], manifest["persistence"]["stateSchema"], manifest["persistence"]["initialState"]]
    if "presentation" in manifest:
        references.append(manifest["presentation"]["entrypoint"])
    expression = manifest.get("expressionIdentity")
    if expression is not None:
        mark = expression["visualMark"]
        if not manifest["name"].strip():
            reject("platform expression identity requires a recognizable name")
        if mark["kind"] == "package":
            references.append(mark["path"])
    ids = set()
    for operation in manifest["operations"]:
        ident = operation["id"]
        if ident in ids:
            reject("platform manifest duplicate operation")
        ids.add(ident)
        if not set(operation["requiredScopes"]).issubset(manifest["permissions"]["scopes"]):
            reject("platform manifest undeclared operation scope")
        references.extend(operation[k] for k in ("inputSchema", "outputSchema", "eventSchema") if k in operation)
    if manifest["schemaVersion"] == "1.1.0":
        requirements = manifest["resources"]["requirements"]
        by_id = {r["id"]: r for r in requirements}
        if len(by_id) != len(requirements):
            reject("platform manifest duplicate resource requirement identity")
        used = set()
        for operation in manifest["operations"]:
            refs = set(operation["resourceRequirements"])
            if not refs.issubset(by_id):
                reject("platform manifest unresolved resource requirement")
            used.update(refs)
            # Additional protected resources cannot substitute for the existing
            # mediated effect and declared permissions boundary.
            protected = [by_id[r] for r in refs
                         if by_id[r]["kind"] in {"data", "network", "credential", "device", "service"}]
            if protected:
                effect = operation["effect"]
                if (effect["kind"] != "mediated-effect"
                        or effect["resource"] != "declared-mediated-resource"
                        or effect.get("resourceBinding") not in manifest["permissions"]["dataAccess"]
                        or not operation["requiredScopes"]):
                    reject("platform manifest protected requirement without declared mediated authority")
            if any(r["kind"] in {"network", "service"} for r in protected) and not manifest["permissions"]["networkDestinations"]:
                reject("platform manifest external resource without destination declaration")
        if used != set(by_id):
            reject("platform manifest unused resource requirement")
    ports = set()
    for port in manifest["ports"]:
        if port["id"] in ports:
            reject("platform manifest duplicate port")
        ports.add(port["id"])
        references.append(port["schema"])
        if port["direction"] == "input":
            matches = [op for op in manifest["operations"] if op["id"] == port.get("operationID")]
            if len(matches) != 1 or matches[0]["inputSchema"] != port["schema"]:
                reject("platform manifest input port not bound to exact operation schema")
        elif "operationID" in port:
            reject("platform manifest output port cannot select an operation")
    for op in manifest["operations"]:
        effect = op["effect"]
        pair = (effect["kind"], effect["resource"])
        allowed = {"none": ("none","none"), "read": ("read-own-state","own-instance"),
                   "replace": ("replace-own-state","own-instance")}
        if effect["kind"] == "mediated-effect":
            if (effect["resource"] != "declared-mediated-resource"
                    or not {"mediatedOperation","resourceBinding"}.issubset(effect)):
                reject("platform manifest mediated effect lacks exact target binding")
        elif pair != allowed[op["stateMode"]] or set(effect) != {"kind","resource"}:
            reject("platform manifest effect/state authority mismatch")
    if manifest["resources"]["cpuMilliseconds"] > manifest["resources"]["executionMilliseconds"] * manifest["resources"]["concurrentInvocations"]:
        reject("platform manifest inconsistent resource ceiling")
    migration = manifest["persistence"].get("migrationOperation")
    if migration is not None and migration not in ids:
        reject("platform manifest undeclared migration operation")
    if any(path not in files for path in references):
        reject("platform manifest unbound payload reference")


def check_platform_reference_host(system: dict) -> None:
    target = system["platformTarget"]
    ref = target["acceptance"]["referenceHost"]
    if (ref["host"], ref["client"], ref["device"], ref["role"]) != (
            "ChatGPT", "native-iPadOS-app", "owner-physical-iPad",
            "mandatory-reference-host-and-end-to-end-proof"):
        reject("platform reference host must be the native ChatGPT iPad app")
    if (not ref["requiredLive"] or not ref["alreadyConnected"]
            or not ref["stableToolAndAppResourceAcrossInstrumentChanges"]
            or not ref["providerIndependentNativeRuntime"]
            or ref["existingMCPTool"] != "fcis.connect"
            or ref["status"] != "NOT_LIVE_ACCEPTED"
            or any(value != 0 for value in ref["requiredCounts"].values())
            or not {"browser", "desktop-app", "synthetic-host", "screenshot-only"}.issubset(ref["notSubstitutableBy"])
            or not {"actual-native-iPad-app-and-version-observation", "actual-MCP-resource-delivery-and-rendered-interaction",
                    "independent-FountainStore-before-after-readback"}.issubset(ref["evidence"])):
        reject("platform native iPad proof boundary drift")
    if [step["step"] for step in ref["scenario"]] != ["baseline","install","discover","play","surface","continuity","replace","remove"]:
        reject("platform reference journey incomplete")
    c = target["protocol"]["packageProof"]["continuity"]
    if (c["installationBoundToProviderSession"] or not c["existingVerifiedOwnerDecisionRequired"]
            or not c["existingAuthorizationInstrumentIsEvaluator"]
            or not c["standingInvocationMayCoverFutureConformingOperations"]
            or c["discoveryMutatesGrants"] or c["renewalRequiresNewConsentWithinValidAuthority"]
            or not c["revocationAndExpiryFailClosed"] or c["differentPrincipalInheritsAuthority"]
            or c["perPackageOwnerApprovalRequiredWithinAuthority"]):
        reject("platform standing authority continuity drift")


def check_platform_graph(graph: dict, protocol: dict, manifests: dict) -> None:
    """Static compatibility witness; the runtime must independently check admission and authority."""
    schema = protocol["ensemble"]["graphSchema"]
    schema_validate(graph, schema, schema)
    nodes = set(graph["nodes"])
    if len(nodes) != len(graph["nodes"]) or nodes != set(manifests):
        reject("platform graph instance identity mismatch")
    edges = set()
    outgoing = {node: [] for node in nodes}
    for edge in graph["edges"]:
        if edge["edgeID"] in edges:
            reject("platform graph duplicate edge")
        edges.add(edge["edgeID"])
        resolved = []
        for field, direction in (("from","output"),("to","input")):
            endpoint = edge[field]
            bound = manifests.get(endpoint["instanceID"])
            if not bound or endpoint["manifestSHA256"] != bound["manifestSHA256"]:
                reject("platform graph stale or unknown endpoint")
            manifest = bound["manifest"]
            ports = [port for port in manifest["ports"] if port["id"] == endpoint["portID"] and port["direction"] == direction]
            if len(ports) != 1 or manifest["files"][ports[0]["schema"]] != endpoint["schemaSHA256"]:
                reject("platform graph undeclared port or schema binding")
            resolved.append(ports[0])
        if edge["from"]["schemaSHA256"] != edge["to"]["schemaSHA256"]:
            reject("platform graph incompatible port schemas")
        if resolved[0]["delivery"] != resolved[1]["delivery"]:
            reject("platform graph delivery mismatch")
        if resolved[0]["delivery"] == "durable" and edge["overflow"] != "backpressure":
            reject("platform graph durable events cannot be dropped")
        dest = manifests[edge["to"]["instanceID"]]["manifest"]
        if edge["queueLimit"] > dest["resources"]["queuedEvents"]:
            reject("platform graph queue ceiling exceeded")
        outgoing[edge["from"]["instanceID"]].append(edge["to"]["instanceID"])
    active, visited = set(), set()
    def visit(node):
        if node in active:
            reject("platform graph cycle requires a separately admitted feedback contract")
        if node not in visited:
            active.add(node)
            for child in outgoing[node]:
                visit(child)
            active.remove(node)
            visited.add(node)
    for node in nodes:
        visit(node)


def check_platform_refinement(target: dict) -> None:
    p = target["protocol"]
    e = p["external"]
    r = e["recovery"]
    if (r["requestIdentityFields"] != ["tenantID","actorID","clientID","resource","idempotencyKey"]
            or not r["reserveBeforeDispatch"] or not r["requestKeyIndependentOfAuthorizationEvent"]
            or not r["readRequiresCurrentAuthority"] or not r["reuseOriginalFingerprint"]
            or r["statusRedispatches"] or set(r["recoverBy"]) !=
            {"executionID","idempotencyKey","authorized-recent-inventory"}):
        reject("platform durable request recovery drift")
    status = e["messages"]["instrument.status"]
    if ({tuple(sorted(b["required"])) for b in status["oneOf"]} !=
            {("executionID","kind"),("idempotencyKey","kind"),("kind","recent")}
            or any(b["additionalProperties"] is not False for b in status["oneOf"])):
        reject("platform status selector boundary drift")
    midi = p["native"]["interoperability"]
    if (midi["compatibilityIsStandardsEvidence"] or midi["hardwareClaim"]
            or not midi["referenceLiveRequiresStandardBinding"]
            or midi["targetCarrier"] == midi["compatibilityCarrier"]
            or midi["release"]["repository"] != "Fountain-Coach/midi2"
            or set(midi["softwareProof"]) != {"owned-Swift-independent-peer","owned-TypeScript-independent-peer","Go-binding-positive-negative-vectors"}):
        reject("platform MIDI2 standards boundary drift")
    graph = p["ensemble"]
    if (graph["newEventBus"] or graph["automaticUndeclaredRouting"]
            or not graph["applicationStateNotRelease"]):
        reject("platform ensemble authority drift")
    automation = p["packageProof"]["automation"]
    if (not automation["oneOwnerStandingDecision"] or automation["exposeSigningKey"]
            or automation["arbitrarySigningEndpoint"] or automation["privateInstallRequiresPublicRelease"]):
        reject("platform trusted development boundary drift")
    if (not p["presentation"]["noPerInstrumentAppRegistration"]
            or not target["acceptance"]["referenceHost"]["referenceSurface"]["packageOwnedRequired"]):
        reject("platform package presentation boundary drift")
    timing = target["acceptance"]["timing"]
    if (timing["activationMaxMilliseconds"] != 5000 or timing["discoveryServerMaxMilliseconds"] != 1000
            or timing["referenceEffectAndReceiptMaxMilliseconds"] != 1000
            or timing["referencePackageMaxBytes"] != 16777216 or timing["automatedTrials"] != 3
            or not timing["measureProviderTransitSeparately"]):
        reject("platform timing acceptance drift")
    if not {"package-owned-surface-digest-and-native-interaction","typed-ensemble-event-and-child-receipt",
            "lost-response-recovery-with-one-effect","standard-MIDI2-independent-software-peer-proof",
            "three-measured-server-timing-trials"}.issubset(target["acceptance"]["referenceHost"]["evidence"]):
        reject("platform refined live evidence incomplete")


def check_platform_protocol(system: dict) -> None:
    check_platform_refinement(system["platformTarget"])
    check_platform_reference_host(system)
    p = system["platformTarget"]["protocol"]
    e = p["external"]
    if set(e["messages"]) != {"instrument.discover", "instrument.invoke", "instrument.status", "instrument.cancel"}:
        reject("platform dynamic message inventory drift")
    for kind, schema in e["messages"].items():
        if schema["additionalProperties"] is not False or schema["properties"]["kind"] != {"const":kind}:
            reject("platform message must be closed and kind-bound")
    invoke = e["messages"]["instrument.invoke"]
    if set(invoke["required"]) != {"kind", "descriptorID", "correlationID", "idempotencyKey", "arguments"} or set(invoke["properties"]) != set(invoke["required"]):
        reject("platform invocation authority boundary drift")
    for phase in ("running","indeterminate","succeeded","failed","cancelled"):
        r = e["results"][phase]
        terminal = phase in ("succeeded","failed","cancelled")
        if r["additionalProperties"] is not False or r["properties"]["terminal"] != {"const":terminal} or ("receiptID" in r["required"]) != terminal:
            reject("platform terminal proof drift")
    n = p["native"]
    if n["invokeTopic"] != "reframe/capability.invoke" or n["eventTopic"] != "reframe/capability.event" or n["maxRecordBytes"] != 16*((n["maxPayloadBytes"]+13)//14):
        reject("platform native wire bound drift")
    if p["packageProof"]["format"]["additionalProperties"] is not False or p["packageProof"]["standingPolicy"]["additionalProperties"] is not False:
        reject("platform proof or standing policy is not closed")
    reference = ROOT / p["reference"]["sourceDirectory"]
    for file in ("README.md","main.go","go.mod","build.py","test_reference.py"):
        if not (reference/file).is_file():
            reject("platform executable reference missing: " + file)

def check_platform_rights(target: dict) -> None:
    rights = target["rights"]
    dev = rights["instrumentDevelopment"]
    if (rights["classification"] != "proprietary" or rights["specificationAccess"] != "public-read"
            or rights["blanketOpenSourceLicence"] or rights["platformRedistributionGranted"]
            or not rights["privateImplementationRemainsPrivate"]
            or not rights["preserveExistingLicencesAndMandatoryRights"]
            or rights["claimsOwnershipOfThirdPartyStandards"]
            or rights["claimsRightsInCustomerOrIndependentDeveloperWork"]
            or dev["scope"] != ["FCIS-INSTRUMENT.template.json","examples/fcis-instrument/"]
            or not dev["compatibleCommercialInstrumentsPermitted"]
            or dev["grantsPlatformAccessOrSigningAuthority"]):
        reject("platform rights boundary drift")
    for path in (rights["rightsNotice"], rights["publicationPolicy"], dev["licencePath"]):
        if not (ROOT / path).is_file():
            reject("platform rights source missing: " + path)
    licence = (ROOT / dev["licencePath"]).read_text(encoding="utf-8")
    if dev["licence"] not in licence or not all(path in licence for path in dev["scope"]):
        reject("platform instrument development permission scope mismatch")


def check_platform_target(system: dict) -> None:
    check_platform_rights(system["platformTarget"])
    check_platform_protocol(system)
    target = system["platformTarget"]
    source = target["source"]
    if (source["repository"] != "Fountain-Coach/.github"
            or source["path"] != "FCIS-PLATFORM.md"
            or source["blobSha"] != blob_sha(ROOT / source["path"])
            or source["url"] != f"https://github.com/{source['repository']}/blob/{source['ref']}/{source['path']}"):
        reject("platform definition immutable source binding mismatch")
    schema = load(ROOT / target["instrument"]["manifestSchema"])
    template = load(ROOT / target["instrument"]["authoringTemplate"])
    check_platform_manifest(template, schema)
    if template["source"]["revision"] != "0" * 40 or any(
            digest != "0" * 64 for digest in template["files"].values()):
        reject("platform authoring template must remain a non-installable example")
    # The current bridge is not expanded or granted authority by a target.
    current = system["capabilitySystem"]["mcp"]
    message = current["connectionDiscovery"]["connectionMessage"]
    if (message["name"] != target["mcp"]["externalTool"]
            or message["securitySchemes"] != [{"type": "oauth2", "scopes": [target["mcp"]["externalScope"]]}]
            or message["directInstrumentCalls"] is not False):
        reject("platform target changes the incumbent single-bridge boundary")


def check(system: dict, api: dict) -> None:
    check_platform_target(system)
    check_runtime_deployment(system, api)
    check_machine_renewal(system, api)
    check_owner_admin(system, api)
    check_connection_discovery(system, api)
    check_authzen(system, api)
    check_learning_acceptance(system, api)
    check_owner_chat(system, api)
    if system["sourcePinPolicy"]["httpContractVersion"] != api["info"]["version"]:
        reject("source-pin contract version differs from canonical HTTP API")
    if system["apis"]["fcis"]["version"] != api["info"]["version"]:
        reject("system HTTP API version differs from canonical HTTP API")
    if system["sourcePinPolicy"]["apiBlobSha"] != blob_sha(OPENAPI):
        reject("canonical FCIS OpenAPI Git blob checksum mismatch")
    if system["sourcePinPolicy"]["stackBlobSha"] != blob_sha(STACK):
        reject("FCIS-STACK.md Git blob checksum mismatch")
    for name, local in [("org", STACK), ("fcisHTTP", OPENAPI)]:
        if system["specificationSources"][name]["blobSha"] != blob_sha(local):
            reject(f"pinned specification blob mismatches {name}")
    if "FCIS-SYSTEM.json" not in STACK.read_text(encoding="utf-8"):
        reject("architecture is not linked to the canonical whole-system object")
    if "Voraussetzungslos" not in STACK.read_text(encoding="utf-8"):
        reject("the standalone architecture is not prerequisite-free")
    api_ops = operation_index(api)
    sys_ops = system["apis"]["fcis"]["operations"]
    if len(api_ops) != len(sys_ops):
        reject("HTTP operation count drift")
    seen = set()
    for row in sys_ops:
        method, path = row["method"], row["path"]
        key = (method, path)
        if key in seen or key not in api_ops:
            reject(f"missing or duplicate system HTTP operation {key}")
        seen.add(key)
        canonical = api_ops[key]
        pointer = "/paths/" + path.replace("~", "~0").replace("/", "~1") + "/" + method.lower()
        if row["id"] != canonical["operationId"] or row["security"] != canonical.get("security", "inherit-source") or row["sourcePointer"] != pointer:
            reject(f"canonical HTTP operation drift: {method} {path}")
    if system["apis"]["fcis"]["schemas"] != list(api["components"]["schemas"]):
        reject("HTTP schema inventory drift")
    if system["apis"]["fcis"]["securitySchemes"] != list(api["components"]["securitySchemes"]):
        reject("HTTP security scheme inventory drift")
    for k, label in [("fcis", "fcisHTTP"), ("fountainstore", "fountainStoreHTTP"), ("secretstore", "secretStoreHTTP")]:
        if len(system["apis"][k]["operations"]) != system["coverageBaseline"][label]:
            reject(f"{k} operation count != coverage baseline")
    for id, source in system["specificationSources"].items():
        if not re.fullmatch("[0-9a-f]{40}", source["ref"]) or not re.fullmatch("[0-9a-f]{40}", source["blobSha"]):
            reject(f"mutable source revision or invalid blob for {id}")
    for asset in system["frontend"]["assets"]:
        if asset not in system["specificationSources"]:
            reject(f"unmapped frontend source {asset}")
    if system["initialization"]["externalDependenciesForFirstStart"]:
        reject("fresh install depends on an existing FCIS system")
    if system["migration"]["requiredForFreshInstall"]:
        reject("existing migration is incorrectly mandatory")
    if system["initialization"]["initialState"]["phase"] != "UNCLAIMED":
        reject("fresh install is not unclaimed")
    if system["knownSpecificationLimitations"]:
        reject("whole-system specification contains acknowledged unresolved gaps")
    for name in ("enroll/options", "enroll/verify"):
        op = api["paths"]["/oauth/owner/passkeys/" + name]["post"]
        required_security = [{"firstOwnerSetup": []}, {"ownerPasskeySession": []}]
        if op["security"] != required_security:
            reject(f"first-owner bootstrap not independently specified in {name}")
    attestation = api["paths"]["/oauth/owner/passkeys/enroll/verify"]["post"]["requestBody"]["content"]["application/json"]["schema"]
    if attestation != {"$ref": "#/components/schemas/FirstOwnerPasskeyAttestation"}:
        reject("WebAuthn registration must not use login assertion body")
    required_ids = set()
    for i, _ in enumerate(system["coverageBaseline"]["domains"]):
        required_ids.add(f"FCIS-DOMAIN-{i+1:02d}")
    for row in sys_ops:
        required_ids.add("HTTP-" + row["id"])
    for key, prefix in (("fountainstore", "STOREHTTP-"), ("secretstore", "CUSTODYHTTP-")):
        for op in system["apis"][key]["operations"]:
            required_ids.add(prefix + op["id"])
    for asset in system["frontend"]["assets"]:
        required_ids.add("UI-ASSET-" + asset)
    for transform in system["frontend"]["sourceBindingReconciliation"]["requiredTransformations"]:
        required_ids.add(transform["id"])
    for command in system["initialization"]["requiredCommands"]:
        required_ids.add("CLI-" + re.sub(r"\W+", "-", command["name"]))
    count = check_atomic_coverage(system, required_ids)
    catalog = system["generation"]["requirementCatalog"]
    if system["generation"]["requirementGate"]["testsAllowedOnlyAfterGeneration"] is not True:
        reject("code generation and runtime tests are not separated")
    if system["designPrinciple"]["defaultProfile"] != "fresh-install":
        reject("default mode must be standalone, not migration")
    print(f"FCIS SPEC SOURCE PASS: schema, {len(sys_ops)} FCIS HTTP operations, "
          f"{count} mandatory requirements, {len(system['specificationSources'])} pinned sources")
    print(f"  SYSTEM SHA-256 {hashlib.sha256(SYSTEM.read_bytes()).hexdigest()}")
    print(f"  OPENAPI SHA-256 {hashlib.sha256(OPENAPI.read_bytes()).hexdigest()}")
    print("  SOURCE ONLY: no Go generation, runtime tests, grants, deployment or production claim")


def main() -> int:
    schema = load(SCHEMA)
    system = load(SYSTEM)
    api = load(OPENAPI)
    schema_validate(system, schema, schema)
    check(system, api)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        print("FCIS SPEC REFUSED:", error, file=sys.stderr)
        sys.exit(1)

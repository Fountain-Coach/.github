#!/usr/bin/env python3
"""Independent JSON Schema 2020-12 source vectors; not runtime acceptance."""
import copy
import hashlib
import importlib.metadata
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

root = Path(__file__).resolve().parents[1]
api = json.loads((root / "FCIS-OPENAPI.json").read_text())
scenario = json.loads((root / "scenarios/fcis-voice-experience-context-v1.json").read_text())
v = scenario["referenceVector"]
schemas = api["components"]["schemas"]
count = 0

def check(name, kind, value, valid):
    global count
    schema = {"$schema": "https://json-schema.org/draft/2020-12/schema",
              "components": {"schemas": schemas},
              "$ref": "#/components/schemas/" + kind}
    Draft202012Validator.check_schema(schemas[kind])
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value))
    if bool(errors) == valid:
        raise AssertionError((name, [e.message for e in errors][:3]))
    count += 1
    print("PASS", name)

check("owner-review", "OwnerVoiceAdmissionDecision", v["reviewRequest"], True)
check("owner-approval", "OwnerVoiceAdmissionDecision", v["approvalRequest"], True)
check("owner-review-result", "OwnerVoiceExperienceReview", v["reviewResponse"], True)
check("delivery-result", "VoiceExperienceDelivery", v["delivery"], True)
ordinary = copy.deepcopy(v["reviewRequest"])
ordinary.pop("experienceContext")
ordinary["contentExchange"] = False
check("incumbent-ordinary-admission", "OwnerVoiceAdmissionDecision", ordinary, True)

def mutate(name, kind, original, transform):
    x = copy.deepcopy(original)
    transform(x)
    check(name, kind, x, False)

approval = v["approvalRequest"]
review = v["reviewRequest"]
delivery = v["delivery"]
mutate("review-cannot-approve", "OwnerVoiceAdmissionDecision", review,
       lambda x: x["experienceContext"].update(expectedExperienceContextSHA256=v["canonicalPacketSHA256"]))
mutate("approval-needs-digest", "OwnerVoiceAdmissionDecision", approval,
       lambda x: x["experienceContext"].pop("expectedExperienceContextSHA256"))
mutate("approval-needs-prefix", "OwnerVoiceAdmissionDecision", approval,
       lambda x: x["experienceContext"].pop("reviewedThrough"))
mutate("approval-needs-evaluation-time", "OwnerVoiceAdmissionDecision", approval,
       lambda x: x["experienceContext"].pop("evaluatedAt"))
mutate("revocation-cannot-disclose", "OwnerVoiceAdmissionDecision", approval,
       lambda x: x.update(revoke=True, operations=[]))
mutate("text-exchange-required", "OwnerVoiceAdmissionDecision", approval,
       lambda x: x.update(contentExchange=False))
mutate("read-operation-required", "OwnerVoiceAdmissionDecision", approval,
       lambda x: x.update(operations=["voice.articulate"]))
mutate("invalid-event-format", "OwnerVoiceAdmissionDecision", approval,
       lambda x: x["experienceContext"]["selection"].update(authorizationEventId="other-event"))
mutate("same-producer-twice", "OwnerVoiceAdmissionDecision", approval,
       lambda x: x["experienceContext"]["selection"]["operationalSources"][1].update(producer="build-execution"))
mutate("private-record-leak", "VoiceExperienceDelivery", delivery,
       lambda x: x["packet"].update(rawOperationalRecord={"secret": "fixture"}))
mutate("private-source-ref-leak", "VoiceExperienceDelivery", delivery,
       lambda x: x["packet"]["ledgers"][1]["assessments"][0].update(sources=[{"id":"private"}]))
mutate("untyped-want-refused", "VoiceExperienceDelivery", delivery,
       lambda x: x["packet"]["ledgers"][1]["assessments"][0].pop("want"))
mutate("unknown-answerer-refused", "VoiceExperienceDelivery", delivery,
       lambda x: x["packet"]["ledgers"][1]["assessments"][0]["want"].update(answerer="execute"))
mutate("settled-with-want-refused", "VoiceExperienceDelivery", delivery,
       lambda x: x["packet"]["ledgers"][1]["assessments"][0].update(state="settled"))

note = {"id":"test-note", "state":"settled", "detail":"Verified historical decision."}
check("settled-without-want", "VoiceExperienceAssessment", note, True)
for state in ("ambiguity","thin","failure"):
    x = dict(note, state=state, want={"answerer":"writer","action":"Resolve this gap."})
    check("typed-" + state, "VoiceExperienceAssessment", x, True)
check("empty-report-remains-present", "VoiceExperienceLedger",
      {"id":"empty-ledger", "title":"Selected source", "isFailureAxis":False,"assessments":[]}, True)

def digest(packet):
    return hashlib.sha256(json.dumps(packet, sort_keys=True, ensure_ascii=False,
        separators=(",",":"), allow_nan=False).encode("utf-8")).hexdigest()
assert digest(delivery["packet"]) == v["canonicalPacketSHA256"] == delivery["experienceContextSHA256"]
changed = copy.deepcopy(delivery["packet"])
changed["ledgers"][2]["assessments"][0]["detail"] += " Changed."
assert digest(changed) != v["canonicalPacketSHA256"]
# The approved text and packet digest are deliberately separate checks.
for content in v["reviewResponse"]["content"]:
    assert hashlib.sha256(content["text"].encode("utf-8")).hexdigest() == content["sha256"]
print("PASS exact text and changed-packet digest vectors")
print("VOICE EXPERIENCE SOURCE VECTOR PASS", count, "schema cases; jsonschema", importlib.metadata.version("jsonschema"))
print("SOURCE ONLY: no delivery, consent, Store receipt, model use or runtime claim")

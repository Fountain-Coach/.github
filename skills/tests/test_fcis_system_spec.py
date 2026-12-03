"""Prerequisite-free FCIS composition source gate (no runtime or Go execution)."""
import copy
import json
from pathlib import Path
import subprocess
import shutil
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = [
    ROOT / "FCIS-SYSTEM.json",
    ROOT / "FCIS-SYSTEM.schema.json",
    ROOT / "scripts/verify_fcis_system_spec.py",
]


class FCISWholeSystemContractTests(unittest.TestCase):
    def test_root_cannot_remove_entire_spec_gate(self):
        for path in REQUIRED:
            self.assertTrue(path.is_file(), f"required canonical source missing: {path}")
        source_ci = (ROOT / "scripts/fcis-ci.sh").read_text(encoding="utf-8")
        self.assertIn("verify_fcis_system_spec.py", source_ci)
        self.assertIn("Missing whole-system FCIS composition", source_ci)

    def test_prerequisite_free_source_contract(self):
        doc = json.loads((ROOT / "FCIS-SYSTEM.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["designPrinciple"]["name"], "Voraussetzungslos")
        self.assertEqual(doc["designPrinciple"]["defaultProfile"], "fresh-install")
        self.assertEqual(doc["initialization"]["externalDependenciesForFirstStart"], [])
        self.assertEqual(doc["initialization"]["initialState"]["phase"], "UNCLAIMED")
        self.assertFalse(doc["migration"]["requiredForFreshInstall"])
        self.assertEqual(doc["knownSpecificationLimitations"], [])
        self.assertGreaterEqual(len(doc["generation"]["requirementCatalog"]), 222)
        self.assertIn("FCIS-SYSTEM.json", (ROOT / "FCIS-STACK.md").read_text(encoding="utf-8"))


    @staticmethod
    def _atomic_fixture():
        sys.path.insert(0, str(ROOT / "scripts"))
        import verify_fcis_system_spec as verifier
        doc = json.loads((ROOT / "FCIS-SYSTEM.json").read_text(encoding="utf-8"))
        base = {row["id"] for row in doc["generation"]["requirementCatalog"]
                if "proofClass" not in row}
        return verifier, doc, base

    def test_exact_atomic_coverage_is_derived_from_source(self):
        verifier, doc, base = self._atomic_fixture()
        count = len(doc["generation"]["requirementCatalog"])
        self.assertGreater(count, 222)
        self.assertEqual(verifier.check_atomic_coverage(doc, base), count)
        self.assertEqual(count, doc["coverageBaseline"]["atomicRequirementCount"])
        self.assertIn("skill-distribution", doc["coverageBaseline"]["atomicRequirementGroups"])
        self.assertEqual(doc["generation"]["requirementGate"]["generatorReceipt"]["initialStatus"], "INCOMPLETE")

    def test_missing_atomic_requirement_fails_closed(self):
        verifier, doc, base = self._atomic_fixture()
        doc["generation"]["requirementCatalog"].pop()
        with self.assertRaisesRegex(ValueError, "coverage catalog mismatch"):
            verifier.check_atomic_coverage(doc, base)

    def test_wrong_atomic_source_pointer_fails_closed(self):
        verifier, doc, base = self._atomic_fixture()
        row = next(r for r in doc["generation"]["requirementCatalog"]
                   if r["id"].startswith("HOST-RECEIPT-"))
        row["sourcePointer"] = "/generation/requiredArtifacts/0"
        with self.assertRaisesRegex(ValueError, "sourcePointer drift"):
            verifier.check_atomic_coverage(doc, base)

    def test_modified_state_machine_fails_atomic_coverage(self):
        verifier, doc, base = self._atomic_fixture()
        doc["initialization"]["stateMachine"].pop()
        with self.assertRaisesRegex(ValueError, "coverage catalog mismatch"):
            verifier.check_atomic_coverage(doc, base)

    def test_reduced_denominator_and_false_completion_refused(self):
        verifier, doc, base = self._atomic_fixture()
        copy_a = copy.deepcopy(doc)
        copy_a["generation"]["requirementGate"]["expectedRequirementCount"] -= 1
        with self.assertRaisesRegex(ValueError, "derived atomic total"):
            verifier.check_atomic_coverage(copy_a, base)
        copy_b = copy.deepcopy(doc)
        copy_b["generation"]["requirementGate"]["generatorReceipt"]["initialStatus"] = "COMPLETE"
        with self.assertRaisesRegex(ValueError, "may not start COMPLETE"):
            verifier.check_atomic_coverage(copy_b, base)

    def test_authzen_authority_and_wire_refusals(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        verifier.check_authzen(doc, api)
        for key, value in (("defaultCapabilities", ["host.describe"]), ("denyStatus", 403),
                           ("status", "deployed"), ("unknownFields", "reject")):
            candidate = copy.deepcopy(api)
            candidate["x-fcis-authzen"][key] = value
            bad_doc = copy.deepcopy(doc)
            bad_doc["authorityAndIdentity"]["authorizationDecision"] = candidate["x-fcis-authzen"]
            with self.assertRaisesRegex(ValueError, "AuthZEN authority"):
                verifier.check_authzen(bad_doc, candidate)
        candidate = copy.deepcopy(api)
        candidate["paths"]["/access/v1/evaluation"]["post"]["security"] = []
        with self.assertRaisesRegex(ValueError, "protected evaluation"):
            verifier.check_authzen(doc, candidate)
        candidate = copy.deepcopy(api)
        candidate["components"]["schemas"]["AuthZENSubject"]["additionalProperties"] = False
        with self.assertRaisesRegex(ValueError, "wire drift"):
            verifier.check_authzen(doc, candidate)

    def test_runtime_deployment_fail_closed(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        verifier.check_runtime_deployment(doc, api)
        for key, value in (
            ("status", "deployed"),
            ("authority", "bearer approval"),
            ("rollback", "restore old Store"),
            ("executor", "public generic shell"),
        ):
            candidate = copy.deepcopy(api)
            candidate["x-fcis-runtime-deployment"][key] = value
            bad = copy.deepcopy(doc)
            bad["authorityAndIdentity"]["runtimeDeployment"] = candidate["x-fcis-runtime-deployment"]
            with self.assertRaisesRegex(ValueError, "runtime deployment"):
                verifier.check_runtime_deployment(bad, candidate)
        for path, method in (
            ("/oauth/owner/deployments", "post"),
            ("/oauth/owner/deployments/{deploymentId}/decision", "post"),
            ("/oauth/owner/deployments/{deploymentId}/activate", "post"),
        ):
            candidate = copy.deepcopy(api)
            candidate["paths"][path][method]["security"] = []
            with self.assertRaisesRegex(ValueError, "owner route"):
                verifier.check_runtime_deployment(doc, candidate)
        candidate = copy.deepcopy(api)
        candidate["components"]["schemas"]["RuntimeDeploymentManifest"]["additionalProperties"] = True
        with self.assertRaisesRegex(ValueError, "closed schema"):
            verifier.check_runtime_deployment(doc, candidate)

    def test_deployment_handoff_is_closed_own_connection_and_owner_decision(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text())
        verifier.check_runtime_deployment(doc, api)
        for mutate in (
            lambda p, m, a: p["messageKinds"].update({"deployment.activate": p["messageKinds"]["deployment.prepare"]}),
            lambda p, m, a: p["messageKinds"]["deployment.inspect"]["inputSchema"]["required"].append("ownerId"),
            lambda p, m, a: m["inputSchema"]["properties"]["mode"].update(const="rollback"),
            lambda p, m, a: p.update(binding="caller-selected deployment"),
            lambda p, m, a: a["components"]["schemas"]["RuntimeDeploymentReview"].update(additionalProperties=True),
        ):
            bad = copy.deepcopy(api)
            d = copy.deepcopy(doc)
            p = bad["x-fcis-runtime-deployment"]["projection"]
            m = bad["paths"]["/mcp"]["post"]["x-fcis-connect"]["connectionMessage"]
            mutate(p, m, bad)
            m["deploymentHandoff"] = copy.deepcopy(p)
            d["authorityAndIdentity"]["runtimeDeployment"] = copy.deepcopy(bad["x-fcis-runtime-deployment"])
            with self.assertRaisesRegex(ValueError, "deployment (projection|handoff)"):
                verifier.check_runtime_deployment(d, bad)

    def test_machine_renewal_owner_ceiling_signed_receipt_and_refusals(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        verifier.check_machine_renewal(doc, api)
        path = "/oauth/host/grants/renew"
        for key, value in (
            ("maximumLeaseMilliseconds", 86400001),
            ("proofFreshnessMilliseconds", 0),
            ("ownerCeiling", "automatic unlimited owner authority"),
            ("authority", "renew expired grants"),
            ("atomicity", "write each grant separately"),
            ("replay", "renew again on any nonce"),
            ("supervision", "use old expiry"),
        ):
            candidate = copy.deepcopy(api)
            bad_doc = copy.deepcopy(doc)
            profile = candidate["paths"][path]["post"]["x-fcis-machine-renewal"]
            profile[key] = value
            bad_doc["authorityAndIdentity"]["hosts"]["machineGrantRenewal"] = profile
            with self.assertRaisesRegex(ValueError, "machine renewal"):
                verifier.check_machine_renewal(bad_doc, candidate)
        candidate = copy.deepcopy(api)
        candidate["components"]["schemas"]["MachineGrantRenewalRequest"]["properties"]["scope"] = {"type": "string"}
        with self.assertRaisesRegex(ValueError, "closed wire schema"):
            verifier.check_machine_renewal(doc, candidate)
        candidate = copy.deepcopy(api)
        candidate["components"]["schemas"]["MachineGrantRenewalReceipt"]["properties"]["evidence"]["properties"].pop("issuerSignature")
        with self.assertRaisesRegex(ValueError, "closed wire schema"):
            verifier.check_machine_renewal(doc, candidate)
        candidate = copy.deepcopy(api)
        candidate["paths"][path]["post"]["security"] = [{"oauthBearer": []}]
        with self.assertRaisesRegex(ValueError, "authority or route"):
            verifier.check_machine_renewal(doc, candidate)


    def test_connection_domain_refusal_preserves_protocol_boundary(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text())
        verifier.check_connection_discovery(doc, api)
        for mutate in (
            lambda p, a: p["refusalResult"]["codes"].pop("skill_revision_conflict"),
            lambda p, a: p["refusalResult"].update(protocolBoundary="always HTTP 200"),
            lambda p, a: a["components"]["schemas"]["FCISConnectionRefusal"].update(additionalProperties=True),
            lambda p, a: p["refusalResult"].update(authority="no authorization needed"),
        ):
            bad = copy.deepcopy(api)
            sysdoc = copy.deepcopy(doc)
            message = bad["paths"]["/mcp"]["post"]["x-fcis-connect"]["connectionMessage"]
            mutate(message, bad)
            sysdoc["capabilitySystem"]["mcp"]["connectionDiscovery"]["connectionMessage"] = copy.deepcopy(message)
            with self.assertRaisesRegex(ValueError, "connection refusal contract drift"):
                verifier.check_connection_discovery(sysdoc, bad)

    def test_owner_admin_requires_explicit_golden_key_decision(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        verifier.check_owner_admin(doc, api)
        base = "/oauth/owner/admin/requests/{requestId}/decision"
        bad = copy.deepcopy(api)
        bad["paths"][base]["post"]["security"] = [{"oauthBearer": []}]
        with self.assertRaisesRegex(ValueError, "Golden Key"):
            verifier.check_owner_admin(doc, bad)
        bad = copy.deepcopy(api)
        bad["components"]["schemas"]["OwnerAdminDecisionInput"]["properties"]["confirm"] = {"type": "boolean"}
        with self.assertRaisesRegex(ValueError, "approve/decline"):
            verifier.check_owner_admin(doc, bad)
        bad = copy.deepcopy(api)
        m = bad["paths"]["/mcp"]["post"]["x-fcis-connect"]["connectionMessage"]
        m["inputSchema"]["properties"]["ownerSession"] = {"type": "string"}
        with self.assertRaisesRegex(ValueError, "caller authority"):
            verifier.check_owner_admin(doc, bad)
        bad = copy.deepcopy(api)
        bad["paths"][base]["post"]["responses"]["200"]["headers"] = {}
        with self.assertRaisesRegex(ValueError, "caching"):
            verifier.check_owner_admin(doc, bad)

    def test_owner_admin_proposal_custody_cannot_be_removed(self):
        verifier, doc, base = self._atomic_fixture()
        doc["persistence"]["logicalCollections"].remove("fcis.owner-admin-requests")
        with self.assertRaisesRegex(ValueError, "coverage catalog mismatch"):
            verifier.check_atomic_coverage(doc, base)

    def test_learning_acceptance_contract(self):
        verifier, doc, base = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        verifier.check_learning_acceptance(doc, api)
        self.assertEqual(verifier.check_atomic_coverage(doc, base),
                         len(doc["generation"]["requirementCatalog"]))

    def test_learning_missing_stage_refusal_and_premature_acceptance(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        for field in ("stages", "evidence", "refusals", "continuousBehavior"):
            candidate = copy.deepcopy(doc)
            candidate["skillAndScenarioSystem"]["learningAcceptance"][field].pop()
            with self.assertRaisesRegex(ValueError, "learning .* coverage/order drift"):
                verifier.check_learning_acceptance(candidate, api)
        candidate = copy.deepcopy(doc)
        candidate["skillAndScenarioSystem"]["learningAcceptance"]["status"] = "LIVE-ACCEPTED"
        with self.assertRaisesRegex(ValueError, "premature acceptance"):
            verifier.check_learning_acceptance(candidate, api)

    def test_continuous_learning_cannot_be_reduced_to_one_example(self):
        verifier, doc, base = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        candidate = copy.deepcopy(doc)
        rows = candidate["skillAndScenarioSystem"]["learningAcceptance"]["continuousBehavior"]
        rows[-1]["id"] = "single-manual-example"
        with self.assertRaisesRegex(ValueError, "learning continuousBehavior coverage/order drift"):
            verifier.check_learning_acceptance(candidate, api)
        candidate = copy.deepcopy(doc)
        candidate["generation"]["requirementCatalog"] = [
            row for row in candidate["generation"]["requirementCatalog"]
            if row["id"] != "LEARN-CYCLE-DEFAULT-ASSESSMENT"]
        with self.assertRaisesRegex(ValueError, "coverage catalog mismatch"):
            verifier.check_atomic_coverage(candidate, base)
        verifier.check_learning_acceptance(doc, api)

    def test_learning_cannot_substitute_source_review_or_drop_authority(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        candidate = copy.deepcopy(api)
        candidate["x-fcis-learning-acceptance"]["reviewEvidenceKind"] = "source-review"
        with self.assertRaisesRegex(ValueError, "learning OpenAPI binding"):
            verifier.check_learning_acceptance(doc, candidate)
        candidate = copy.deepcopy(api)
        candidate["paths"]["/oauth/owner/skills/{skillName}/drafts/{draftId}/review"]["post"]["security"] = []
        with self.assertRaisesRegex(ValueError, "learning operation authorization"):
            verifier.check_learning_acceptance(doc, candidate)

    def test_learning_removal_fails_atomic_coverage(self):
        verifier, doc, base = self._atomic_fixture()
        doc["generation"]["requirementCatalog"] = [
            row for row in doc["generation"]["requirementCatalog"]
            if row["id"] != "LEARN-STAGE-FRESH-CONSUMPTION"]
        with self.assertRaisesRegex(ValueError, "coverage catalog mismatch"):
            verifier.check_atomic_coverage(doc, base)

    def test_owner_chat_contract_and_atomic_coverage(self):
        verifier, doc, base = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        verifier.check_owner_chat(doc, api)
        self.assertEqual(verifier.check_atomic_coverage(doc, base),
                         len(doc["generation"]["requirementCatalog"]))

    def test_owner_chat_refuses_paid_or_unverified_reasoning(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        for field, value in (("additionalInferenceChargeCeilingMinor", 1),
                             ("noPaidFallback", False), ("workspaceCreditsAllowed", True),
                             ("automaticRechargeAllowed", True), ("ownerBillingMutationAllowed", True),
                             ("unknownEntitlement", "dispatch")):
            candidate = copy.deepcopy(doc)
            candidate["reasoningAndConversationSystem"]["policy"][field] = value
            with self.assertRaisesRegex(ValueError, "subscription-only reasoning policy drift"):
                verifier.check_owner_chat(candidate, api)
        for field in ("subscriptionOnly", "additionalInferenceChargeCeilingMinor", "disclosureConsent"):
            candidate = copy.deepcopy(api)
            candidate["components"]["schemas"]["OwnerReasoningTurnCreate"]["required"].remove(field)
            with self.assertRaisesRegex(ValueError, "owner chat send boundary drift"):
                verifier.check_owner_chat(doc, candidate)

    def test_owner_chat_refuses_missing_history_and_authorization(self):
        verifier, doc, _ = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        candidate = copy.deepcopy(doc)
        candidate["persistence"]["logicalCollections"].remove("fcis.messages")
        with self.assertRaisesRegex(ValueError, "owner conversation custody drift"):
            verifier.check_owner_chat(candidate, api)
        candidate = copy.deepcopy(api)
        candidate["paths"]["/oauth/owner/conversations"]["get"]["security"] = []
        with self.assertRaisesRegex(ValueError, "owner chat operation authorization drift"):
            verifier.check_owner_chat(doc, candidate)
        candidate = copy.deepcopy(doc)
        candidate["reasoningAndConversationSystem"]["status"] = "LIVE-ACCEPTED"
        with self.assertRaisesRegex(ValueError, "owner chat premature acceptance"):
            verifier.check_owner_chat(candidate, api)

    def test_situated_reference_contract_is_optional_and_bound(self):
        verifier, doc, base = self._atomic_fixture()
        api = json.loads((ROOT / "FCIS-OPENAPI.json").read_text(encoding="utf-8"))
        verifier.check_situated_context(doc, api)
        for edit, error in (
            (lambda a: a["components"]["schemas"]["OwnerReasoningTurnCreate"]["required"].append("situatedContext"), "must be optional"),
            (lambda a: a["components"]["schemas"]["OwnerSituatedContext"]["required"].remove("expectedContextSHA256"), "exact source and consent"),
            (lambda a: a["components"]["schemas"]["OwnerSituatedContext"]["properties"]["situation"]["properties"]["wiringState"]["enum"].remove("unwired"), "empty and unwired"),
            (lambda a: a["components"]["schemas"]["OwnerReasoningTurn"]["properties"].update(situatedContext={}), "must not persist"),
            (lambda a: a["components"]["schemas"]["OwnerConversationError"]["properties"]["error"]["enum"].remove("context_conflict"), "refusal coverage"),
            (lambda a: a["x-fcis-owner-chat"]["situatedReasoning"]["newOperations"].append("invented"), "scope or acceptance"),
        ):
            candidate = copy.deepcopy(api)
            edit(candidate)
            with self.assertRaisesRegex(ValueError, error):
                verifier.check_situated_context(doc, candidate)
        candidate = copy.deepcopy(doc)
        candidate["generation"]["requirementCatalog"] = [x for x in candidate["generation"]["requirementCatalog"] if x["id"] != "CHAT-REQ-DOMAIN-CONTEXT-BINDING"]
        with self.assertRaisesRegex(ValueError, "coverage catalog mismatch"):
            verifier.check_atomic_coverage(candidate, base)


    def test_platform_target_contract_is_closed_and_source_bound(self):
        verifier, doc, _ = self._atomic_fixture()
        schema = verifier.load(ROOT / "FCIS-SYSTEM.schema.json")
        verifier.schema_validate(doc, schema, schema)
        verifier.check_platform_target(doc)
        for edit in (
            lambda x: x.pop("platformTarget"),
            lambda x: x["platformTarget"]["acceptance"]["requiredCounts"].update(platformRebuilds=1),
            lambda x: x["platformTarget"]["trust"].update(discoveryGrantsExecution=True),
            lambda x: x["platformTarget"]["mcp"].update(directInstrumentTools=True),
            lambda x: x["platformTarget"]["installation"].update(neverExecuteUnverifiedBytes=False),
            lambda x: x["platformTarget"]["voices"].update(creationRequiresPlatformRelease=True),
            lambda x: x["platformTarget"]["inspizient"].update(additionalApprovalAuthority=True),
        ):
            candidate = copy.deepcopy(doc)
            edit(candidate)
            with self.assertRaises(ValueError):
                verifier.schema_validate(candidate, schema, schema)
        doc["platformTarget"]["source"]["blobSha"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "immutable source binding"):
            verifier.check_platform_target(doc)

    def test_ssh_administration_policy_preserves_external_authority(self):
        verifier, doc, _ = self._atomic_fixture()
        schema = verifier.load(ROOT / "FCIS-SYSTEM.schema.json")
        verifier.schema_validate(doc, schema, schema)
        verifier.check_platform_target(doc)
        for key in ("verifiedSSHHostIdentityRequired", "delegatedOperatingSystemPermissionsRequired",
                    "artifactProvenanceAndIntegrityRequired", "atomicCompletePackageReplacement",
                    "preserveStateAndRecoverablePredecessor", "independentResultReadbackRequired",
                    "preserveExternalClientAuthenticationScopeAndRevocation",
                    "preserveApplicableDistributionAdmission",
                    "retainIncumbentControlsUntilCompatibleReplacementProven"):
            candidate = copy.deepcopy(doc)
            candidate["platformTarget"]["trust"]["administration"][key] = False
            with self.assertRaises(ValueError):
                verifier.schema_validate(candidate, schema, schema)
        for key in ("routineAdditionalGoldenKeyCeremonyRequired", "externalClientAuthorityFromSSH",
                    "arbitraryExternalSSHBridge", "standaloneInitializationRequiresSSH"):
            candidate = copy.deepcopy(doc)
            candidate["platformTarget"]["trust"]["administration"][key] = True
            with self.assertRaises(ValueError):
                verifier.schema_validate(candidate, schema, schema)
        candidate = copy.deepcopy(doc)
        candidate["platformTarget"]["trust"].pop("administration")
        with self.assertRaises(ValueError):
            verifier.schema_validate(candidate, schema, schema)
        candidate = copy.deepcopy(doc)
        candidate["platformTarget"]["trust"]["administration"]["status"] = "DEPLOYED"
        with self.assertRaises(ValueError):
            verifier.schema_validate(candidate, schema, schema)
        self.assertIn("### 20. The Convention of Administration", (ROOT / "FCIS-PLATFORM.md").read_text())
        self.assertIn("platformTarget.trust.administration", (ROOT / "AGENTS.md").read_text())
        self.assertIn("20-the-convention-of-administration", (ROOT / "FCIS-STACK.md").read_text())

    def test_canvas_is_a_first_class_midi2_instrument(self):
        verifier, doc, _ = self._atomic_fixture()
        schema = verifier.load(ROOT / "FCIS-SYSTEM.schema.json")
        verifier.schema_validate(doc, schema, schema)
        verifier.check_platform_target(doc)
        for key, value in doc["platformTarget"]["canvas"]["instrument"].items():
            candidate = copy.deepcopy(doc)
            policy = candidate["platformTarget"]["canvas"]["instrument"]
            policy.pop(key)
            with self.assertRaises(ValueError):
                verifier.schema_validate(candidate, schema, schema)
            candidate = copy.deepcopy(doc)
            policy = candidate["platformTarget"]["canvas"]["instrument"]
            policy[key] = not value if isinstance(value, bool) else "LIVE_ACCEPTED"
            with self.assertRaises(ValueError):
                verifier.schema_validate(candidate, schema, schema)
        candidate = copy.deepcopy(doc)
        candidate["platformTarget"]["canvas"].pop("instrument")
        with self.assertRaises(ValueError):
            verifier.schema_validate(candidate, schema, schema)
        self.assertIn("Every FCIS Canvas is a first-class, independently addressable MIDI2 instrument",
                      (ROOT / "FCIS-PLATFORM.md").read_text())
        self.assertIn("platformTarget.canvas.instrument", (ROOT / "AGENTS.md").read_text())

    def test_native_representation_preserves_installation_authority(self):
        verifier, doc, _ = self._atomic_fixture()
        schema = verifier.load(ROOT / "FCIS-SYSTEM.schema.json")
        verifier.schema_validate(doc, schema, schema)
        verifier.check_platform_target(doc)
        for key, value in doc["platformTarget"]["canvas"]["nativeRepresentation"].items():
            if isinstance(value, bool):
                candidate = copy.deepcopy(doc)
                candidate["platformTarget"]["canvas"]["nativeRepresentation"][key] = not value
                with self.assertRaises(ValueError):
                    verifier.schema_validate(candidate, schema, schema)
        candidate = copy.deepcopy(doc)
        candidate["platformTarget"]["canvas"].pop("nativeRepresentation")
        with self.assertRaises(ValueError):
            verifier.schema_validate(candidate, schema, schema)
        candidate = copy.deepcopy(doc)
        candidate["platformTarget"]["canvas"]["nativeRepresentation"]["status"] = "DEPLOYED"
        with self.assertRaises(ValueError):
            verifier.schema_validate(candidate, schema, schema)
        self.assertIn("### 21. The Convention of Native Representation", (ROOT / "FCIS-PLATFORM.md").read_text())
        self.assertIn("platformTarget.canvas.nativeRepresentation", (ROOT / "AGENTS.md").read_text())
        self.assertIn("21-the-convention-of-native-representation", (ROOT / "FCIS-STACK.md").read_text())

    def test_cli_instrumentation_preserves_complete_representation_and_authority(self):
        verifier, doc, _ = self._atomic_fixture()
        schema = json.loads((ROOT / "FCIS-SYSTEM.schema.json").read_text())
        verifier.schema_validate(doc, schema, schema)
        verifier.check_platform_target(doc)
        for key in ("oneReusableWrapperImplementation", "completeNativeInterfaceRepresentable",
                    "hostResolvesExecutableAndExecutionContext", "resourceAndEffectScopedAuthorityRequired",
                    "preserveIncumbentControlsUntilCompatibleReplacementProven"):
            bad = copy.deepcopy(doc)
            bad["platformTarget"]["instrument"]["cliInstrumentation"][key] = False
            with self.assertRaises(ValueError):
                verifier.schema_validate(bad, schema, schema)
        for key in ("arbitraryInterfaceSubsetAccepted", "representationGrantsExecution",
                    "arbitraryExternalExecutor", "refusedOperationMayBeCircumvented",
                    "newTransportOrMCPRegistrationPerCLI", "perCLIHostOrWrapperChangesRequired",
                    "localBuildIsCompletion"):
            bad = copy.deepcopy(doc)
            bad["platformTarget"]["instrument"]["cliInstrumentation"][key] = True
            with self.assertRaises(ValueError):
                verifier.schema_validate(bad, schema, schema)
        bad = copy.deepcopy(doc)
        bad["platformTarget"]["instrument"]["cliInstrumentation"]["acceptance"].pop()
        with self.assertRaises(ValueError):
            verifier.schema_validate(bad, schema, schema)
        bad = copy.deepcopy(doc)
        bad["platformTarget"]["instrument"]["cliInstrumentation"]["status"] = "DEPLOYED"
        with self.assertRaises(ValueError):
            verifier.schema_validate(bad, schema, schema)
        bad = copy.deepcopy(doc)
        bad["platformTarget"]["instrument"].pop("cliInstrumentation")
        with self.assertRaises(ValueError):
            verifier.schema_validate(bad, schema, schema)
        self.assertIn("platformTarget.instrument.cliInstrumentation", (ROOT / "AGENTS.md").read_text())
        self.assertIn("### 22. The Convention of CLI Instrumentation", (ROOT / "FCIS-PLATFORM.md").read_text())

    def test_connectivity_contract_is_closed_and_preserves_authority(self):
        verifier, doc, _ = self._atomic_fixture()
        schema = verifier.load(ROOT / "FCIS-SYSTEM.schema.json")
        verifier.schema_validate(doc, schema, schema)
        verifier.check_platform_target(doc)
        path = doc["platformTarget"]["midi2"]["connectivity"]
        for key, value in path.items():
            candidate = copy.deepcopy(doc)
            policy = candidate["platformTarget"]["midi2"]["connectivity"]
            policy.pop(key)
            with self.assertRaises(ValueError):
                verifier.schema_validate(candidate, schema, schema)
            if isinstance(value, bool):
                candidate = copy.deepcopy(doc)
                candidate["platformTarget"]["midi2"]["connectivity"][key] = not value
                with self.assertRaises(ValueError):
                    verifier.schema_validate(candidate, schema, schema)
        for key in ("standards", "acceptance"):
            for field, value in path[key].items():
                candidate = copy.deepcopy(doc)
                policy = candidate["platformTarget"]["midi2"]["connectivity"][key]
                policy.pop(field)
                with self.assertRaises(ValueError):
                    verifier.schema_validate(candidate, schema, schema)
                candidate = copy.deepcopy(doc)
                policy = candidate["platformTarget"]["midi2"]["connectivity"][key]
                policy[field] = (not value if isinstance(value, bool) else
                                 value + 1 if isinstance(value, int) else
                                 value[:-1] if isinstance(value, list) else "unverified")
                with self.assertRaises(ValueError):
                    verifier.schema_validate(candidate, schema, schema)
        self.assertEqual(path["selectionMode"], "adaptive")
        self.assertEqual(path["standardPorts"], {"turnUDP": 3478, "turnTLS": 5349, "domainHTTPS": 443})
        self.assertIn("turn-tls-tcp", path["pathPreference"])
        self.assertIn("turn-tls-tcp", path["acceptance"]["pathCases"])
        for key, value in (("selectionMode", "degraded"),
                           ("standardPorts", {"turnUDP": 3478, "turnTLS": 443, "domainHTTPS": 443}),
                           ("pathPreference", list(reversed(path["pathPreference"]))),
                           ("preservedAcrossPathChange", path["preservedAcrossPathChange"][:-1]),
                           ("status", "LIVE_ACCEPTED"), ("extraProtocol", "unreviewed")):
            candidate = copy.deepcopy(doc)
            candidate["platformTarget"]["midi2"]["connectivity"][key] = value
            with self.assertRaises(ValueError):
                verifier.schema_validate(candidate, schema, schema)
        candidate = copy.deepcopy(doc)
        candidate["platformTarget"]["midi2"].pop("connectivity")
        with self.assertRaises(ValueError):
            verifier.schema_validate(candidate, schema, schema)
        self.assertIn("### 23. The Convention of Connectivity", (ROOT / "FCIS-PLATFORM.md").read_text())
        self.assertIn("Connectivity is adaptive. Transport is selected according to context. Instrument semantics remain invariant.", (ROOT / "FCIS-PLATFORM.md").read_text())
        for path in ("AGENTS.md", "FCIS-STACK.md"):
            self.assertIn("platformTarget.midi2.connectivity", (ROOT / path).read_text())

    def test_instrument_manifest_template_and_negative_cases(self):
        verifier, _, _ = self._atomic_fixture()
        schema = verifier.load(ROOT / "FCIS-INSTRUMENT.schema.json")
        template = verifier.load(ROOT / "FCIS-INSTRUMENT.template.json")
        verifier.check_platform_manifest(template, schema)
        for edit in (
            lambda x: x.update(unknownPrivilege=True),
            lambda x: x.update(entrypoint="../escape"),
            lambda x: x["files"].update({"../escape":"a" * 64}),
            lambda x: x["files"].update({"manifest.json":"a" * 64}),
            lambda x: x["operations"].append(copy.deepcopy(x["operations"][0])),
            lambda x: x["operations"][0].update(inputSchema="schemas/missing.json"),
            lambda x: x["operations"][0].update(requiredScopes=["example.undeclared"]),
            lambda x: x["persistence"].update(migrationOperation="example.hello.missing"),
        ):
            candidate = copy.deepcopy(template)
            edit(candidate)
            with self.assertRaises(ValueError):
                verifier.check_platform_manifest(candidate, schema)


    def test_voice_expression_policy_and_legacy_manifest(self):
        verifier, doc, _ = self._atomic_fixture()
        schema = verifier.load(ROOT / "FCIS-SYSTEM.schema.json")
        verifier.schema_validate(doc, schema, schema)
        for key in ("identityGrantsAuthority", "requiresNewProviderRegistration",
                    "requiresNewVoiceService", "requiresNewPackageForInstanceRefinement",
                    "requiresPlatformReleaseForInstanceRefinement"):
            candidate = copy.deepcopy(doc)
            candidate["platformTarget"]["voices"]["expressionIdentity"][key] = True
            with self.assertRaises(ValueError):
                verifier.schema_validate(candidate, schema, schema)
        candidate = copy.deepcopy(doc)
        candidate["platformTarget"]["voices"].pop("expressionIdentity")
        with self.assertRaises(ValueError):
            verifier.schema_validate(candidate, schema, schema)
        schema = verifier.load(ROOT / "FCIS-INSTRUMENT.schema.json")
        template = verifier.load(ROOT / "FCIS-INSTRUMENT.template.json")
        verifier.check_platform_manifest(template, schema)
        candidate = copy.deepcopy(template)
        candidate["expressionIdentity"] = {
            "visualMark": {"kind": "ensemble"},
            "voice": {"faculty": "Observe", "articulation": "Attentive and precise"}
        }
        verifier.check_platform_manifest(candidate, schema)
        candidate["expressionIdentity"]["voice"]["acousticCharacter"] = "Measured and clear"
        candidate["expressionIdentity"]["visualMark"] = {
            "kind": "package", "path": "presentation/mark.png", "mediaType": "image/png"
        }
        candidate["files"]["presentation/mark.png"] = "0" * 64
        verifier.check_platform_manifest(candidate, schema)
        for edit in (
            lambda x: x["files"].pop("presentation/mark.png"),
            lambda x: x["expressionIdentity"]["visualMark"].update(path="../escape.png"),
            lambda x: x["expressionIdentity"]["visualMark"].update(path="https://example.com/mark.png"),
            lambda x: x["expressionIdentity"]["visualMark"].update(mediaType="image/svg+xml"),
            lambda x: x["expressionIdentity"]["voice"].pop("faculty"),
            lambda x: x["expressionIdentity"]["voice"].update(articulation="  "),
            lambda x: x["expressionIdentity"]["voice"].update(providerVoiceID="external"),
            lambda x: x["expressionIdentity"].update(grants=["owner"]),
        ):
            invalid = copy.deepcopy(candidate)
            edit(invalid)
            with self.assertRaises(ValueError):
                verifier.check_platform_manifest(invalid, schema)

    def test_resource_provisioning_contract_and_legacy_compatibility(self):
        verifier, doc, _ = self._atomic_fixture()
        system_schema = verifier.load(ROOT / "FCIS-SYSTEM.schema.json")
        verifier.schema_validate(doc, system_schema, system_schema)
        verifier.check_platform_target(doc)
        for key in ("declarationGrantsAuthority", "availabilityGrantsAuthority",
                    "newRegistryOrProvisioningService",
                    "secretValuesInManifestOrWire",
                    "perInstrumentHostChangesForSupportedContracts"):
            bad = copy.deepcopy(doc)
            bad["platformTarget"]["instrument"]["resourceProvisioning"][key] = True
            with self.assertRaises(ValueError):
                verifier.schema_validate(bad, system_schema, system_schema)
        for key in ("legacyAuthorityPreserved", "unknownManifestVersionRefused",
                    "hostResolvesActualBinding", "bindBeforeDispatch",
                    "currentAuthorityAtProtectedAccessAndEffect"):
            bad = copy.deepcopy(doc)
            bad["platformTarget"]["instrument"]["resourceProvisioning"][key] = False
            with self.assertRaises(ValueError):
                verifier.schema_validate(bad, system_schema, system_schema)
        self.assertIn("### 24. The Convention of Resources", (ROOT / "FCIS-PLATFORM.md").read_text())
        for path in ("AGENTS.md", "FCIS-STACK.md"):
            self.assertIn("platformTarget.instrument.resourceProvisioning", (ROOT / path).read_text())

        schema = verifier.load(ROOT / "FCIS-INSTRUMENT.schema.json")
        legacy = verifier.load(ROOT / "FCIS-INSTRUMENT.template.json")
        verifier.check_platform_manifest(legacy, schema)
        empty = copy.deepcopy(legacy)
        empty["schemaVersion"] = "1.1.0"
        empty["resources"]["requirements"] = []
        empty["operations"][0]["resourceRequirements"] = []
        verifier.check_platform_manifest(empty, schema)
        for kind, access in (("compute", "use"), ("instrument", "invoke")):
            composed = copy.deepcopy(empty)
            composed["resources"]["requirements"] = [
                {"id": "faculty", "kind": kind, "contract": "example.faculty",
                 "version": "1.0.0", "access": access}]
            composed["operations"][0]["resourceRequirements"] = ["faculty"]
            verifier.check_platform_manifest(composed, schema)
        candidate = copy.deepcopy(empty)
        requirements = [
            {"id":"workspace","kind":"data","contract":"example.workspace","version":"1.0.0","access":"read"},
            {"id":"peer","kind":"network","contract":"example.peer","version":"1.0.0","access":"use"},
            {"id":"account","kind":"credential","contract":"example.account","version":"1.0.0","access":"use"},
            {"id":"native-cli","kind":"native","contract":"example.cli","version":"1.0.0","access":"invoke"},
        ]
        candidate["resources"]["requirements"] = requirements
        op = candidate["operations"][0]
        op["resourceRequirements"] = [r["id"] for r in requirements]
        op["effect"] = {"kind":"mediated-effect","resource":"declared-mediated-resource",
                        "mediatedOperation":op["id"],"resourceBinding":"example-bound-context"}
        op["stateMode"] = "none"
        candidate["permissions"]["dataAccess"] = ["example-bound-context"]
        candidate["permissions"]["networkDestinations"] = ["example.peer"]
        verifier.check_platform_manifest(candidate, schema)
        for edit in (
            lambda x:x.update(schemaVersion="1.0.0"),
            lambda x:x.update(schemaVersion="2.0.0"),
            lambda x:x["resources"].pop("requirements"),
            lambda x:x["operations"][0].pop("resourceRequirements"),
            lambda x:x["resources"]["requirements"].append(dict(x["resources"]["requirements"][0],access="write")),
            lambda x:x["operations"][0]["resourceRequirements"].append("missing"),
            lambda x:x["operations"][0]["resourceRequirements"].append("workspace"),
            lambda x:x["operations"][0]["resourceRequirements"].remove("account"),
            lambda x:x["resources"]["requirements"][0].update(kind="unknown"),
            lambda x:x["resources"]["requirements"][0].update(version="latest"),
            lambda x:x["resources"]["requirements"][0].update(path="/private"),
            lambda x:x["resources"]["requirements"][2].update(secret="not-allowed"),
            lambda x:x["resources"]["requirements"][0].update(access="admin"),
            lambda x:x["permissions"].update(dataAccess=[]),
            lambda x:x["permissions"].update(networkDestinations=[]),
            lambda x:x["operations"][0].update(requiredScopes=[]),
            lambda x:x["operations"][0].update(effect={"kind":"none","resource":"none"}),
        ):
            bad = copy.deepcopy(candidate)
            edit(bad)
            with self.assertRaises(ValueError):
                verifier.check_platform_manifest(bad, schema)

    def test_dynamic_instrument_wire_contract(self):
        verifier, doc, _ = self._atomic_fixture()
        verifier.check_platform_protocol(doc)
        p = doc["platformTarget"]["protocol"]["external"]
        invoke = p["messages"]["instrument.invoke"]
        valid = {"kind":"instrument.invoke","descriptorID":"a"*64,"correlationID":"correlation-01","idempotencyKey":"idempotency-01","arguments":{"value":"hello"}}
        verifier.schema_validate(valid, invoke, invoke)
        for key in ("hostID","scope","command","tenantID","manifestPath"):
            with self.assertRaises(ValueError):
                verifier.schema_validate(dict(valid, **{key:"caller-supplied"}), invoke, invoke)
        for phase in ("succeeded","failed","cancelled"):
            self.assertIn("receiptID",p["results"][phase]["required"])
        self.assertNotIn("receiptID",p["results"]["indeterminate"]["properties"])
        candidate=copy.deepcopy(doc)
        candidate["platformTarget"]["protocol"]["external"]["results"]["indeterminate"]["properties"]["terminal"]={"const":True}
        with self.assertRaisesRegex(ValueError,"terminal proof"):
            verifier.check_platform_protocol(candidate)

    @unittest.skipUnless(shutil.which("go"), "Executable reference requires optional Go compiler; source gate is independent")
    def test_executable_instrument_reference(self):
        completed = subprocess.run(
            [sys.executable, str(ROOT / "examples/fcis-instrument/test_reference.py")],
            cwd=ROOT, capture_output=True, text=True, timeout=220, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("REFERENCE PASS", completed.stdout)

    def test_native_ipad_is_mandatory_reference_not_a_runtime_dependency(self):
        verifier, doc, _ = self._atomic_fixture()
        verifier.check_platform_reference_host(doc)
        for edit in (
            lambda x: x["acceptance"]["referenceHost"].update(client="browser"),
            lambda x: x["acceptance"]["referenceHost"].update(requiredLive=False),
            lambda x: x["acceptance"]["referenceHost"].update(providerIndependentNativeRuntime=False),
            lambda x: x["acceptance"]["referenceHost"]["requiredCounts"].update(perInstrumentPasskeyPrompts=1),
            lambda x: x["acceptance"]["referenceHost"]["evidence"].remove("independent-FountainStore-before-after-readback"),
            lambda x: x["protocol"]["packageProof"]["continuity"].update(installationBoundToProviderSession=True),
            lambda x: x["protocol"]["packageProof"]["continuity"].update(discoveryMutatesGrants=True),
            lambda x: x["protocol"]["packageProof"]["continuity"].update(standingInvocationMayCoverFutureConformingOperations=False),
            lambda x: x["protocol"]["packageProof"]["continuity"].update(revocationAndExpiryFailClosed=False),
        ):
            candidate = copy.deepcopy(doc)
            edit(candidate["platformTarget"])
            with self.assertRaises(ValueError):
                verifier.check_platform_reference_host(candidate)

    def test_durable_status_selectors_and_refinement_invariants(self):
        verifier, doc, _ = self._atomic_fixture()
        target = doc["platformTarget"]
        verifier.check_platform_refinement(target)
        status = target["protocol"]["external"]["messages"]["instrument.status"]
        base = {"kind": "instrument.status"}
        for selector in ({"executionID":"a"*64}, {"idempotencyKey":"request-0001","afterSequence":3}, {"recent":True,"limit":5}):
            verifier.schema_validate(dict(base, **selector), status, status)
        for selector in ({}, {"executionID":"a"*64,"idempotencyKey":"request-0001"}, {"recent":True,"afterSequence":0}, {"recent":True,"limit":101}, {"recent":True,"tenantID":"foreign"}):
            with self.assertRaises(ValueError):
                verifier.schema_validate(dict(base, **selector), status, status)
        for edit in (
            lambda x:x["protocol"]["external"]["recovery"].update(statusRedispatches=True),
            lambda x:x["protocol"]["external"]["recovery"].update(requestKeyIndependentOfAuthorizationEvent=False),
            lambda x:x["protocol"]["native"]["interoperability"].update(compatibilityIsStandardsEvidence=True),
            lambda x:x["protocol"]["ensemble"].update(newEventBus=True),
            lambda x:x["protocol"]["packageProof"]["automation"].update(arbitrarySigningEndpoint=True),
            lambda x:x["acceptance"]["referenceHost"]["referenceSurface"].update(packageOwnedRequired=False),
            lambda x:x["acceptance"]["timing"].update(activationMaxMilliseconds=60000),
        ):
            candidate=copy.deepcopy(target)
            edit(candidate)
            with self.assertRaises(ValueError):
                verifier.check_platform_refinement(candidate)

    def test_manifest_declared_ports_and_effects(self):
        verifier, _, _ = self._atomic_fixture()
        schema=verifier.load(ROOT/"FCIS-INSTRUMENT.schema.json")
        template=verifier.load(ROOT/"FCIS-INSTRUMENT.template.json")
        verifier.check_platform_manifest(template,schema)
        for edit in (
            lambda x:x["ports"][0].update(schema="schemas/absent.json"),
            lambda x:x["ports"][0].update(direction="input"),
            lambda x:x["ports"].append(copy.deepcopy(x["ports"][0])),
            lambda x:x["operations"][0]["effect"].update(resource="declared-mediated-resource"),
            lambda x:x["operations"][0]["effect"].update(kind="mediated-effect"),
            lambda x:x["resources"].update(concurrentInvocations=33),
        ):
            candidate=copy.deepcopy(template)
            edit(candidate)
            with self.assertRaises(ValueError):
                verifier.check_platform_manifest(candidate,schema)

    def test_proprietary_platform_and_scoped_development_rights(self):
        verifier, doc, _ = self._atomic_fixture()
        target = doc["platformTarget"]
        verifier.check_platform_rights(target)
        for edit in (
            lambda x:x.update(classification="open-source"),
            lambda x:x.update(blanketOpenSourceLicence=True),
            lambda x:x.update(platformRedistributionGranted=True),
            lambda x:x.update(preserveExistingLicencesAndMandatoryRights=False),
            lambda x:x.update(claimsRightsInCustomerOrIndependentDeveloperWork=True),
            lambda x:x["instrumentDevelopment"]["scope"].append("FCIS-SYSTEM.json"),
            lambda x:x["instrumentDevelopment"].update(grantsPlatformAccessOrSigningAuthority=True),
        ):
            candidate=copy.deepcopy(target)
            edit(candidate["rights"])
            with self.assertRaises(ValueError):
                verifier.check_platform_rights(candidate)

    def test_exact_spec_and_http_contract_consistency(self):
        completed = subprocess.run(
            [sys.executable, str(ROOT / "scripts/verify_fcis_system_spec.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("SOURCE PASS", completed.stdout)
        self.assertIn("SOURCE ONLY", completed.stdout)


if __name__ == "__main__":
    unittest.main()

# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.MODEL_MATRIX.TESTS
# TAG: LEEWAY.AGENT_LEE.MODEL_MATRIX.NEGATIVE.TESTS.V2
# WHAT = Strict hosted tests for concurrent matrix admission, provider attestation and authoritative aggregation.
# WHY = Review 7787466413: FULL_MATRIX must fail on serialization, membership gaps and unverified results.
# WHO = OpenCode outside contributor under LeeWay Standards.
# WHERE = agent-lee-live/test_model_matrix.py.
# WHEN = 2026-12-16.
# HOW = Synthetic conforming provider and negative fixtures; no real inference claimed.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Intermediate matrix tests. Synthetic providers are not model inference evidence."""

import time
import unittest
import uuid

import model_matrix as mm

H = "a" * 64


def entry(model_id, modality="text", **overrides):
    value = {
        "id": model_id, "modality": modality, "admitted": True, "qualification": "FIXTURE",
        "tokenizerSha256": H, "catalogSha256": H, "implementationSha256": H,
        "issuerVerified": True, "expiryValid": True,
    }
    value.update(overrides)
    return value


def manifest(entries=None):
    return {
        "source": "FIXTURE_MODEL_HUB_MANIFEST", "revision": "fixture-1",
        "models": entries if entries is not None else [
            entry("gemma-3-1b-q4km"), entry("qwen-3-5-4b-local"),
            entry("gemma-4-e4b-local"), entry("qwen3-vl-8b", "multimodal"),
            entry("wan2.1-t2v-1.3b", "video"),
            entry("ollama-legacy", admitted=True, backend="ollama"),
        ],
    }


def grant_budget(ids, concurrent=None):
    return {
        "maxConcurrent": concurrent if concurrent is not None else len(ids),
        "grants": {item: "grant-" + str(index + 1) for index, item in enumerate(ids)},
        "aggregateGrant": "aggregate-grant",
    }


def provider_factory(delay=0.04, fail_id=None, empty_id=None, mismatch_id=None):
    def provide(**request):
        if request["model_id" if "model_id" in request else "modelId"] == fail_id:
            raise RuntimeError("SYNTHETIC_FAILURE")
        time.sleep(delay)
        model_id = request["modelId"]
        value = {
            "modelId": model_id, "requestId": request["requestId"],
            "tenant": request["tenant"], "turnId": request["turnId"],
            "sessionId": "provider-session-" + request["requestId"],
            "text": "proposal from " + model_id,
            "tokenizerSha256": request["tokenizerSha256"],
            "executionStart": time.monotonic(), "executionEnd": time.monotonic() + delay,
            "evidence": {"resultSha256": H},
            "verification": {"independentVerified": True, "receiptSha256": H},
        }
        if model_id == empty_id:
            value["text"] = ""
        if model_id == mismatch_id:
            value["tenant"] = "other-tenant"
        return value
    return provide


def mc_factory(authoritative=True, mismatch=False):
    def evaluate(payload):
        return {
            "evaluationAuthoritative": authoritative,
            "turnId": payload["turnId"], "tenant": payload["tenant"],
            "modelSet": [] if mismatch else sorted(payload["intendedMembers"]),
            "unifiedText": "One unified governed response.",
        }
    return evaluate


class MatrixStrictTests(unittest.TestCase):
    def setUp(self):
        self.reconciled = mm.reconcile_manifest(manifest(), "text")
        self.ids = [spec.model_id for spec in self.reconciled["admitted"]]

    def clean_reconciled(self):
        return mm.reconcile_manifest(manifest([entry(item) for item in self.ids]), "text")

    def test_01_reconciliation_reports_exclusions(self):
        reasons = {item["modelId"]: item["reason"] for item in self.reconciled["exclusions"]}
        self.assertEqual(reasons.get("wan2.1-t2v-1.3b"), "MODALITY_INCOMPATIBLE")
        self.assertEqual(reasons.get("ollama-legacy"), "FORBIDDEN_BACKEND")
        self.assertEqual(len(self.reconciled["intended"]), 6)
        self.assertTrue(self.reconciled["inventoryIsNotGrant"])

    def test_02_duplicate_and_malformed_rejected(self):
        with self.assertRaises(mm.MatrixError):
            mm.reconcile_manifest(manifest([entry("a"), entry("a")]), "text")
        with self.assertRaises(mm.MatrixError):
            mm.reconcile_manifest(manifest(["not-a-dict"]), "text")

    def test_03_full_matrix_concurrent_ok(self):
        target = mm.select_models(self.clean_reconciled(), mm.FULL_MATRIX, [])
        result = mm.dispatch(target, mm.FULL_MATRIX, "task", "tenant", str(uuid.uuid4()),
                             provider_factory(), grant_budget(self.ids), False)
        self.assertEqual(result["status"], "FULL_MATRIX_OK")
        self.assertTrue(result["overlap"]["observed"])
        self.assertEqual(result["overlap"]["source"], "PROVIDER_ATTESTED_INTERVALS")
        self.assertEqual(len({m["sessionId"] for m in result["models"]}), len(target))

    def test_04_serial_full_matrix_rejected(self):
        target = mm.select_models(self.clean_reconciled(), mm.FULL_MATRIX, [])
        with self.assertRaises(mm.MatrixError) as caught:
            mm.dispatch(target, mm.FULL_MATRIX, "task", "tenant", str(uuid.uuid4()),
                        provider_factory(0.001), grant_budget(self.ids, 1), False)
        self.assertIn("CONCURRENCY_CAPACITY_INSUFFICIENT", str(caught.exception))

    def test_05_single_and_team(self):
        single = mm.select_models(self.reconciled, mm.SINGLE_MODEL, [self.ids[0]])
        result = mm.dispatch(single, mm.SINGLE_MODEL, "task", "tenant", str(uuid.uuid4()),
                             provider_factory(), grant_budget([self.ids[0]]), False)
        self.assertEqual(result["status"], "OK")
        team_ids = self.ids[:2]
        team = mm.select_models(self.reconciled, mm.MODEL_TEAM, team_ids)
        team_result = mm.dispatch(team, mm.MODEL_TEAM, "task", "tenant", str(uuid.uuid4()),
                                  provider_factory(), grant_budget(team_ids), False)
        self.assertEqual(team_result["status"], "TEAM_OK")

    def test_06_missing_grants_and_partial_admission(self):
        with self.assertRaises(mm.MatrixError):
            mm.select_models(self.reconciled, mm.MODEL_TEAM, [self.ids[0], "not-admitted"])
        with self.assertRaises(mm.MatrixError) as no_grant:
            mm.dispatch(mm.select_models(self.reconciled, mm.SINGLE_MODEL, [self.ids[0]]),
                        mm.SINGLE_MODEL, "task", "tenant", str(uuid.uuid4()),
                        provider_factory(), {"maxConcurrent": 1, "grants": {}, "aggregateGrant": "g"}, False)
        self.assertIn("MODEL_GRANT_NOT_ADMITTED", str(no_grant.exception))

    def test_07_provider_result_gates(self):
        target = mm.select_models(self.reconciled, mm.SINGLE_MODEL, [self.ids[0]])
        cases = [
            ("PROVIDER_RESULT_EMPTY", provider_factory(empty_id=self.ids[0])),
            ("PROVIDER_RESULT_BINDING_MISMATCH", provider_factory(mismatch_id=self.ids[0])),
            ("FAILED", provider_factory(fail_id=self.ids[0])),
        ]
        for expected, provider in cases:
            result = mm.dispatch(target, mm.SINGLE_MODEL, "task", "tenant", str(uuid.uuid4()),
                                 provider, grant_budget([self.ids[0]]), False)
            self.assertIn(expected, result["models"][0]["status"])

    def test_08_full_matrix_failed_member_blocks(self):
        target = mm.select_models(self.clean_reconciled(), mm.FULL_MATRIX, [])
        result = mm.dispatch(target, mm.FULL_MATRIX, "task", "tenant", str(uuid.uuid4()),
                             provider_factory(fail_id=self.ids[0]), grant_budget(self.ids), False)
        self.assertEqual(result["status"], "FULL_MATRIX_INCOMPLETE")
        with self.assertRaises(mm.MatrixError):
            mm.aggregate(result, "persona", mc_factory())

    def test_09_authoritative_mc_binding(self):
        target = mm.select_models(self.clean_reconciled(), mm.FULL_MATRIX, [])
        execution = mm.dispatch(target, mm.FULL_MATRIX, "task", "tenant", str(uuid.uuid4()),
                                provider_factory(), grant_budget(self.ids), False)
        unified = mm.aggregate(execution, "canonical persona", mc_factory())
        self.assertEqual(unified["schema"], "leeway.agent-lee.unified-response.v2")
        self.assertEqual(len(unified["provenance"]), len(target))
        with self.assertRaises(mm.MatrixError):
            mm.aggregate(execution, "persona", mc_factory(authoritative=False))
        with self.assertRaises(mm.MatrixError):
            mm.aggregate(execution, "persona", mc_factory(mismatch=True))

    def test_10_cancellation_propagated(self):
        seen = {}
        def provider(**request):
            seen["cancel"] = request["cancel"]
            return provider_factory()(**request)
        target = mm.select_models(self.reconciled, mm.SINGLE_MODEL, [self.ids[0]])
        mm.dispatch(target, mm.SINGLE_MODEL, "task", "tenant", str(uuid.uuid4()),
                    provider, grant_budget([self.ids[0]]), True)
        self.assertTrue(seen["cancel"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


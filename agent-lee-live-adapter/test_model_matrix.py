# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.MODEL_MATRIX.TESTS
# TAG: LEEWAY.AGENT_LEE.MODEL_MATRIX.TESTS.V1
# WHAT = Hosted deterministic tests for concurrent SINGLE_MODEL, MODEL_TEAM and FULL_MATRIX dispatch.
# WHY = Prove overlapping execution intervals, isolated sessions and one governed unified response without real inference claims.
# WHO = OpenCode outside contributor under LeeWay Standards.
# WHERE = agent-lee-live-adapter/test_model_matrix.py.
# WHEN = 2026-12-16.
# HOW = Synthetic provider with bounded delay, immutable manifest fixture, Machine Consciousness evaluator fixture.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Intermediate matrix tests. Synthetic providers are not model inference evidence."""

import unittest
import uuid

import model_matrix

MANIFEST = {
    "schema": "leeway.model-hub.runtime-manifest.v1",
    "models": [
        {"id": "gemma-3-1b-q4km", "modality": "text", "admitted": True, "qualification": "FIXTURE",
         "tokenizerSha256": "a" * 64, "catalogSha256": "b" * 64},
        {"id": "qwen-3-5-4b-local", "modality": "text", "admitted": True, "qualification": "FIXTURE",
         "tokenizerSha256": "c" * 64, "catalogSha256": "d" * 64},
        {"id": "gemma-4-e4b-local", "modality": "text", "admitted": True, "qualification": "FIXTURE",
         "tokenizerSha256": "e" * 64, "catalogSha256": "f" * 64},
        {"id": "qwen3-vl-8b", "modality": "multimodal", "admitted": True, "qualification": "FIXTURE",
         "tokenizerSha256": "1" * 64, "catalogSha256": "2" * 64},
        {"id": "wan2.1-t2v-1.3b", "modality": "video", "admitted": True, "qualification": "FIXTURE",
         "tokenizerSha256": "3" * 64, "catalogSha256": "4" * 64},
        {"id": "ollama-legacy", "modality": "text", "admitted": True, "backend": "ollama",
         "tokenizerSha256": "5" * 64, "catalogSha256": "6" * 64},
    ],
}


def synthetic_provider(delay=0.05):
    def provide(**request):
        import time
        time.sleep(delay)
        return {
            "text": "proposal from " + request["model_id"],
            "evidence": "synthetic-request-" + request["request_id"],
            "modelId": request["model_id"],
            "sessionId": request["session_id"],
        }
    return provide


def mc_evaluator(models):
    return {
        "evaluated": True,
        "unifiedText": "Unified governed response from " + str(len(models)) + " admitted models.",
        "conflicts": [],
        "authority": "SYNTHETIC_MC_EVALUATOR_FIXTURE",
    }


class MatrixTests(unittest.TestCase):
    def setUp(self):
        self.specs = model_matrix.reconcile_manifest(MANIFEST, "text")

    def test_01_reconciliation_excludes_video_and_forbidden_backends(self):
        ids = [item.model_id for item in self.specs]
        self.assertIn("gemma-3-1b-q4km", ids)
        self.assertIn("qwen3-vl-8b", ids)
        self.assertNotIn("wan2.1-t2v-1.3b", ids)
        self.assertNotIn("ollama-legacy", ids)

    def test_02_single_model(self):
        chosen = model_matrix.select_models(self.specs, model_matrix.SINGLE_MODEL,
                                            ["gemma-3-1b-q4km"])
        result = model_matrix.dispatch(chosen, model_matrix.SINGLE_MODEL, "task", "tenant",
                                       str(uuid.uuid4()), synthetic_provider(), {}, False)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(len(result["models"]), 1)

    def test_03_team_overlap_and_isolation(self):
        chosen = model_matrix.select_models(
            self.specs, model_matrix.MODEL_TEAM, ["gemma-3-1b-q4km", "qwen-3-5-4b-local"])
        result = model_matrix.dispatch(chosen, model_matrix.MODEL_TEAM, "task", "tenant",
                                       str(uuid.uuid4()), synthetic_provider(), {}, False)
        self.assertTrue(result["overlap"]["observed"])
        self.assertEqual(len(result["models"]), 2)
        requests = {item["requestId"] for item in result["models"]}
        sessions = {item["sessionId"] for item in result["models"]}
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(sessions), 2)

    def test_04_full_matrix_all_admitted_concurrently(self):
        chosen = model_matrix.select_models(self.specs, model_matrix.FULL_MATRIX, [])
        self.assertEqual(len(chosen), len(self.specs))
        result = model_matrix.dispatch(chosen, model_matrix.FULL_MATRIX, "task", "tenant",
                                       str(uuid.uuid4()), synthetic_provider(0.08), {}, False)
        self.assertEqual(result["status"], "OK")
        self.assertTrue(result["overlap"]["observed"])
        self.assertEqual(len(result["models"]), len(self.specs))
        self.assertEqual(len({m["sessionId"] for m in result["models"]}), len(self.specs))

    def test_05_no_silent_subset(self):
        with self.assertRaises(model_matrix.MatrixError) as caught:
            model_matrix.select_models(self.specs, model_matrix.SINGLE_MODEL,
                                       ["not-admitted-model"])
        self.assertIn("SINGLE_MODEL_REQUIRES_ONE_ADMITTED_MODEL", str(caught.exception))
        with self.assertRaises(model_matrix.MatrixError) as team:
            model_matrix.select_models(self.specs, model_matrix.MODEL_TEAM,
                                       ["gemma-3-1b-q4km", "not-admitted-model"])
        self.assertIn("TEAM_MODEL_NOT_ADMITTED", str(team.exception))

    def test_06_aggregation_one_unified_response(self):
        chosen = model_matrix.select_models(self.specs, model_matrix.FULL_MATRIX, [])
        execution = model_matrix.dispatch(chosen, model_matrix.FULL_MATRIX, "task", "tenant",
                                          str(uuid.uuid4()), synthetic_provider(), {}, False)
        unified = model_matrix.aggregate(execution, "canonical persona system", mc_evaluator)
        self.assertEqual(unified["schema"], "leeway.agent-lee.unified-response.v1")
        self.assertEqual(unified["personaSystem"], "canonical persona system")
        self.assertEqual(len(unified["provenance"]), len(chosen))
        self.assertIn("Unified governed response", unified["unifiedText"])

    def test_07_failed_member_blocks_full_matrix(self):
        def failing(**request):
            if request["model_id"] == "qwen-3-5-4b-local":
                raise RuntimeError("SYNTHETIC_FAILURE")
            return synthetic_provider()(**request)
        chosen = model_matrix.select_models(self.specs, model_matrix.FULL_MATRIX, [])
        execution = model_matrix.dispatch(chosen, model_matrix.FULL_MATRIX, "task", "tenant",
                                          str(uuid.uuid4()), failing, {}, False)
        self.assertEqual(execution["status"], "FULL_MATRIX_INCOMPLETE")
        with self.assertRaises(model_matrix.MatrixError) as blocked:
            model_matrix.aggregate(execution, "persona", mc_evaluator)
        self.assertIn("AGGREGATION_BLOCKED", str(blocked.exception))

    def test_08_concurrency_budget(self):
        chosen = model_matrix.select_models(self.specs, model_matrix.FULL_MATRIX, [])
        execution = model_matrix.dispatch(chosen, model_matrix.FULL_MATRIX, "task", "tenant",
                                          str(uuid.uuid4()), synthetic_provider(0.05),
                                          {"maxConcurrent": 1}, False)
        self.assertEqual(len(execution["models"]), len(chosen))
        self.assertFalse(execution["overlap"]["observed"])

    def test_09_video_task_includes_modality_specialist(self):
        specs = model_matrix.reconcile_manifest(MANIFEST, "video")
        ids = [item.model_id for item in specs]
        self.assertIn("wan2.1-t2v-1.3b", ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)

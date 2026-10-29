"""Deploy-1 30(a): the reranker device is recorded by the parity run itself and merged as recorded (never a GPU-holder
check at merge time). No model is loaded: embed.reranker is a fake."""
from __future__ import annotations

import types
import unittest
from unittest import mock

from deploy import acceptance, parity


def fake_embed(name="Intel(R) Arc(TM) Graphics (iGPU)", arch="GPU 12.70.4"):
    calls = []

    def reranker(model):
        calls.append(model)
        return "tok", types.SimpleNamespace(device_name=name, device_architecture=arch)
    return types.SimpleNamespace(reranker=reranker, calls=calls)


class ParityDeviceTest(unittest.TestCase):
    def test_30a_parity_records_the_device_of_the_reranker_it_loads(self):
        e, sink = fake_embed(), []
        parity.record_reranker_device(e, sink)
        self.assertEqual(sink, [])
        tok, model = e.reranker("bge")
        self.assertEqual((tok, model.device_name), ("tok", "Intel(R) Arc(TM) Graphics (iGPU)"))
        self.assertEqual(e.calls, ["bge"], "the real loader is still called")
        self.assertEqual(sink, [{"device_name": "Intel(R) Arc(TM) Graphics (iGPU)", "device_architecture": "GPU 12.70.4"}])

    def test_30a_merge_uses_the_recorded_device_not_a_gpu_holder_check(self):
        dev = {"device_name": "Intel(R) Arc(TM) Graphics (iGPU)", "device_architecture": "GPU 12.70.4"}
        with mock.patch.object(acceptance, "live_allowed", side_effect=AssertionError("must not be consulted")), \
                mock.patch("deploy.worker.gpu_ok", side_effect=AssertionError("must not be consulted")):
            live, why = acceptance.igpu_status({"reranker_device": dev})
            self.assertIs(live, True)
            self.assertIn("Intel(R) Arc(TM) Graphics", why)
            live, why = acceptance.igpu_status({"reranker_device": None})  # --no-igpu run, or nothing to score
            self.assertIs(live, False)
            self.assertIn("loaded no reranker", why)

    def test_30a_reused_parity_without_device_field_is_null_with_reason(self):
        live, why = acceptance.igpu_status({"n": 547, "compared": 547, "n_differences": 0, "needs_igpu": []})
        self.assertIsNone(live)
        self.assertIn("no reranker_device field", why)

    def test_30a_only_an_intel_gpu_counts_as_the_iGPU(self):
        for dev in ({"device_name": "CPU", "device_architecture": None},
                    {"device_name": "NVIDIA RTX", "device_architecture": "GPU: vendor=0x10de arch=v8"},
                    {"device_name": "Intel(R) Core CPU", "device_architecture": "CPU"}):
            live, why = acceptance.igpu_status({"reranker_device": dev})
            self.assertIs(live, False, dev)
            self.assertIn("not an Intel GPU", why)
        live, _ = acceptance.igpu_status({"reranker_device": {"device_name": "Intel(R) UHD Graphics (iGPU)",
                                                              "device_architecture": "GPU: vendor=0x8086 arch=v12.3.0"}})
        self.assertIs(live, True)

    def _good(self, **over):
        code = {f: acceptance.sha256_file(acceptance.REPO / "deploy" / f) for f in parity.CODE_FILES}
        return {"n": 547, "compared": 547, "n_differences": 0, "needs_igpu": [], "code_sha256": code,
                "reranker_device": {"device_name": "Intel(R) UHD Graphics (iGPU)",
                                    "device_architecture": "GPU: vendor=0x8086 arch=v12.3.0"}} | over

    def test_30a_met_needs_recorded_code_hashes_equal_to_the_current_files(self):
        self.assertEqual(acceptance.parity_status(self._good()), "met")
        self.assertEqual(sorted(parity.CODE_FILES), ["parity.py", "search.py", "tiers.py"])
        no_code = self._good()
        del no_code["code_sha256"]
        self.assertEqual(acceptance.parity_status(no_code), "pending")
        self.assertIn("no code_sha256", acceptance.code_status(no_code)[1])
        for f in parity.CODE_FILES:
            bad = self._good()
            bad["code_sha256"] = bad["code_sha256"] | {f: "0" * 64}
            self.assertEqual(acceptance.parity_status(bad), "pending", f)
            self.assertIn(f, acceptance.code_status(bad)[1])
        self.assertEqual(acceptance.parity_status(self._good(reranker_device={"device_name": "CPU", "device_architecture": None})),
                         "pending")
        self.assertEqual(acceptance.parity_status(self._good(n_differences=1)), "not met")


if __name__ == "__main__":
    unittest.main()

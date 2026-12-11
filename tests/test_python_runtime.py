import unittest

from python_runtime import PROFILES, runtime_issues


class PythonRuntimeTest(unittest.TestCase):
    def test_cpu_torch_is_not_a_cuda_runtime(self):
        info = {
            "packages": {name: {"status": "ok"} for name in PROFILES["cuda"]},
            "pip_check": {"exit_code": 0},
        }
        info["packages"]["torch"]["details"] = {"build": "CPU", "available": False}
        self.assertTrue(runtime_issues(info,"cuda"))
        info["packages"]["torch"]["details"] = {"build": "12.8", "available": True}
        self.assertEqual(runtime_issues(info,"cuda"), [])

    def test_dependency_conflict_is_reported_for_ai(self):
        info = {
            "packages": {name: {"status": "ok"} for name in PROFILES["openvino"]},
            "pip_check": {"exit_code": 1, "output": "optimum-intel requires another transformers version"},
        }
        self.assertIn(info["pip_check"]["output"], runtime_issues(info,"openvino"))
        self.assertEqual(runtime_issues(info,"core"), [])


if __name__ == "__main__":
    unittest.main()

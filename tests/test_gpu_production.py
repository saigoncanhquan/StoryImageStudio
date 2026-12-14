import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

from dependencies import GpuModel, verify_gpu_snapshots
from gpu_ai import generate


class ModelIntegrityTest(unittest.TestCase):
    def test_verify_rejects_same_size_corruption_and_reports_missing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"gpu").mkdir()
            (root/"gpu"/"correct").write_bytes(b"abcd")
            (root/"gpu"/"changed").write_bytes(b"wxyz")
            sha256 = hashlib.sha256(b"abcd").hexdigest()
            manifest = {"gpu_snapshots": [{"id": "test", "destination": "gpu",
                                           "files": [{"filename": name, "bytes": 4, "sha256": sha256}
                                                     for name in ("correct", "changed", "missing")]}]}
            with patch("dependencies.DOWNLOADS", manifest):
                rows = verify_gpu_snapshots(SimpleNamespace(data=root))
            self.assertEqual([row["verified"] for row in rows], [True, False, False])
            self.assertEqual(rows[1]["bytes"], 4)
            self.assertIsNone(rows[2]["sha256"])
            self.assertIsNotNone(rows[2]["error"])


class BackgroundMilestoneTest(unittest.TestCase):
    def test_milestones_include_cache_hits_and_load_pipeline_only_once(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root/"config.json"
            config.write_text("{}", encoding="utf-8")
            model = GpuModel(root, None, None, (config,))
            environments = {str(i): {"prompt": f"Scene {i}", "seed": i} for i in range(1,6)}
            rendered = []

            class TestEngine:
                def __init__(self, model, profile, requested_batch):
                    rendered.append("loaded")

                def batches(self, requests, dimensions):
                    rendered.extend(seed for _, seed in requests)
                    for _, seed in requests:
                        image = Image.new("RGB", dimensions, (seed,0,0))
                        image.putpixel((0,0), (255,255,255))
                        yield [image], .1

                def metrics(self):
                    return {"model_loading_seconds": .2}

                def close(self):
                    rendered.append("closed")

            def run(keys):
                return generate("sdxs-cuda", model, environments, keys, None, root/"cache", 1,
                                lambda: None, (4,4), (1,3,5))

            with (
                patch.dict(os.environ, {"STORYIMAGESTUDIO_CACHE_DIR":str(root/"runtime-cache")}),
                patch("gpu_ai.importlib.metadata.version", return_value="test"),
                patch("gpu_ai.CudaImageEngine", TestEngine),
            ):
                run(["1","3","4"])
                rendered.clear()
                images, mixed = run(list(environments))
                self.assertEqual(rendered, ["loaded",2,5,"closed"])
                self.assertEqual(mixed["background_cache_hits"], 3)
                self.assertEqual(list(mixed["to_checkpoint_seconds"]), [1,3,5])
                self.assertEqual([images[key].getpixel((1,1))[0] for key in environments], [1,2,3,4,5])
                rendered.clear()
                _, warm = run(list(environments))
                self.assertEqual(rendered, [])
                self.assertEqual(warm["background_cache_hits"], 5)
                self.assertEqual(list(warm["to_checkpoint_seconds"]), [1,3,5])


if __name__ == "__main__":
    unittest.main()

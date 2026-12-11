import tempfile
from pathlib import Path
import os
import unittest
from unittest.mock import patch

from paths import PathManager


class PathManagerTest(unittest.TestCase):
    def test_default_is_sibling(self):
        source = Path.cwd()/"test-source"
        with patch.dict(os.environ, {"STORYIMAGESTUDIO_DATA_DIR": ""}):
            paths = PathManager(source)
        self.assertEqual(paths.data,source.with_name("StoryImageStudioData").resolve())

    def test_config_relative_and_environment_priority(self):
        source = Path(tempfile.gettempdir())/"source"
        with patch.object(Path,"is_file",return_value=True), patch.object(
                Path,"read_text",return_value='{"data_dir":"config-runtime"}'):
            with patch.dict(os.environ,{"STORYIMAGESTUDIO_DATA_DIR":""}):
                self.assertEqual(PathManager(source).data,(source/"config-runtime").resolve())
            with patch.dict(os.environ,{"STORYIMAGESTUDIO_DATA_DIR":"env-runtime"}):
                self.assertEqual(PathManager(source).data,(source/"env-runtime").resolve())

    def test_legacy_asset_is_used_when_runtime_has_no_copy(self):
        source = Path.cwd()
        legacy = source/"assets/characters/actor.glb"
        with patch.dict(os.environ,{"STORYIMAGESTUDIO_DATA_DIR":"runtime-data"}):
            paths = PathManager(source)
        with patch.object(Path,"is_file",lambda path: path==legacy):
            self.assertEqual(paths.asset(source/"examples/story.json","actor.glb","characters"),legacy.resolve())


if __name__ == "__main__":
    unittest.main()

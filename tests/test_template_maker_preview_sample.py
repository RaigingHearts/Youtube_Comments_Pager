"""Regression checks for the template maker's fixed bundled preview samples.

These tests intentionally use only the Python standard library so they can run
without importing the PyQt5 GUI module.
"""
import ast
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
MAKER = ROOT / "pager_template_maker"
DEFAULT = MAKER / "default"


def read_json(name):
    with (DEFAULT / name).open("r", encoding="utf-8") as stream:
        return json.load(stream)


class TemplateMakerPreviewSampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.video = read_json("dummy-video-info.json")
        cls.comments = read_json("dummy-comments.json")
        cls.channel = read_json("dummy-channel-info.json")

    def test_video_channel_and_comment_ids_are_consistent(self):
        video_item = self.video["items"][0]
        channel_item = self.channel["items"][0]
        video_id = video_item["id"]
        channel_id = channel_item["id"]

        self.assertEqual(video_item["snippet"]["channelId"], channel_id)
        self.assertTrue(self.comments)
        for response in self.comments:
            for thread in response["items"]:
                snippet = thread["snippet"]
                self.assertEqual(snippet["videoId"], video_id)
                self.assertEqual(snippet["channelId"], channel_id)
                parent_id = snippet["topLevelComment"]["id"]
                for reply in thread.get("replies", {}).get("comments", []):
                    self.assertEqual(reply["snippet"]["videoId"], video_id)
                    self.assertEqual(reply["snippet"]["channelId"], channel_id)
                    self.assertEqual(reply["snippet"]["parentId"], parent_id)

    def test_normal_preview_loads_only_bundled_dummy_files(self):
        source = (MAKER / "main.py").read_text(encoding="utf-8")
        module = ast.parse(source)
        maker_class = next(node for node in module.body
                           if isinstance(node, ast.ClassDef) and node.name == "TemplateDesignerApp")
        method = next(node for node in maker_class.body
                      if isinstance(node, ast.FunctionDef) and node.name == "_get_dummy_data")
        method_source = ast.get_source_segment(source, method)

        self.assertIn("dummy_dir", method_source)
        self.assertIn("dummy-video-info.json", method_source)
        self.assertIn("dummy-comments.json", method_source)
        self.assertIn("dummy-channel-info.json", method_source)
        self.assertNotIn("video_info_raw_", method_source)
        self.assertNotIn("comments_raw_", method_source)
        self.assertNotIn("channel_info_raw_", method_source)


if __name__ == "__main__":
    unittest.main()

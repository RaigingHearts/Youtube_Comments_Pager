import json
import logging
import os
import tempfile
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

import main
import gui
from main import get_video_id_from_data_folder, process_youtube_comments


def make_comment(comment_id, text, author="TestUser"):
    return {
        "id": comment_id,
        "snippet": {
            "authorDisplayName": author,
            "authorProfileImageUrl": "https://example.com/avatar.png",
            "textDisplay": text,
            "publishedAt": "2026-01-01T00:00:00Z",
            "likeCount": 1,
        },
    }


def make_thread(comment_id, inline_replies=None):
    item = {
        "snippet": {
            "topLevelComment": make_comment(comment_id, "parent-" + comment_id),
            "totalReplyCount": len(inline_replies or []),
        }
    }
    if inline_replies is not None:
        item["replies"] = {"comments": inline_replies}
    return item


def make_thread_page(*items):
    return {"items": list(items)}


def make_reply_page(*items):
    return {"items": list(items)}


class JSONInputLoadingTests(unittest.TestCase):
    def test_loads_valid_empty_json_list(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False) as file:
            file.write("[]")
            filepath = file.name
        try:
            self.assertEqual(main.load_json_data(filepath), [])
        finally:
            os.remove(filepath)

    def test_missing_json_raises_with_path_and_cause(self):
        filepath = os.path.join(tempfile.gettempdir(), "pager-missing-input-test.json")
        if os.path.exists(filepath):
            os.remove(filepath)
        with self.assertRaises(main.JSONInputError) as raised:
            main.load_json_data(filepath)
        self.assertEqual(raised.exception.filepath, filepath)
        self.assertIsInstance(raised.exception.cause, FileNotFoundError)

    def test_invalid_json_raises_with_path_and_cause(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False) as file:
            file.write("{invalid json")
            filepath = file.name
        try:
            with self.assertRaises(main.JSONInputError) as raised:
                main.load_json_data(filepath)
            self.assertEqual(raised.exception.filepath, filepath)
            self.assertIsInstance(raised.exception.cause, json.JSONDecodeError)
        finally:
            os.remove(filepath)


class OptionalMetadataValidationTests(unittest.TestCase):
    def test_discards_video_metadata_when_snippet_is_not_an_object(self):
        malformed = {"items": [{"snippet": "unexpected string"}]}
        with self.assertLogs("main", level="WARNING") as captured:
            result = main.validate_optional_metadata(malformed, "動画情報Raw")
        self.assertIsNone(result)
        self.assertTrue(any("snippetがオブジェクトではありません" in message
                           for message in captured.output), captured.output)

    def test_discards_channel_metadata_when_high_thumbnail_is_not_an_object(self):
        malformed = {
            "items": [{"snippet": {"thumbnails": {"high": "unexpected string"}}}]
        }
        with self.assertLogs("main", level="WARNING") as captured:
            result = main.validate_optional_metadata(malformed, "チャンネル情報Raw")
        self.assertIsNone(result)
        self.assertTrue(any("thumbnails.high" in message for message in captured.output),
                        captured.output)

    def test_preserves_valid_empty_items(self):
        data = {"items": []}
        self.assertIs(main.validate_optional_metadata(data, "動画情報Raw"), data)

    def test_warns_when_existing_reply_raw_contains_json_null(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False) as file:
            file.write("null")
            filepath = file.name
        try:
            with self.assertLogs("main", level="WARNING") as captured:
                result = main.load_optional_reply_data(filepath)
            self.assertIsNone(result)
            self.assertTrue(any("トップレベル値がnull" in message
                               and filepath in message
                               for message in captured.output), captured.output)
        finally:
            os.remove(filepath)


class DataFolderNameTests(unittest.TestCase):
    def test_extracts_video_id_from_current_timestamp_folder(self):
        self.assertEqual(
            get_video_id_from_data_folder("youtube_data_9SAhwYXG4Uc_2026-11-27_01_46_19"),
            "9SAhwYXG4Uc",
        )

    def test_accepts_legacy_date_only_folder(self):
        self.assertEqual(
            get_video_id_from_data_folder("youtube_data_9SAhwYXG4Uc_2026-11-27"),
            "9SAhwYXG4Uc",
        )

    def test_rejects_invalid_folder_name(self):
        self.assertIsNone(get_video_id_from_data_folder("youtube_data_invalid_2026-11-27"))

    def test_rejects_folder_name_with_trailing_text(self):
        self.assertIsNone(
            get_video_id_from_data_folder(
                "youtube_data_9SAhwYXG4Uc_2026-11-27_extra"
            )
        )

    def test_rejects_folder_name_with_out_of_range_month_and_day(self):
        self.assertIsNone(
            get_video_id_from_data_folder(
                "youtube_data_9SAhwYXG4Uc_2026-99-99_12_00_00"
            )
        )

    def test_rejects_nonexistent_calendar_date(self):
        self.assertIsNone(
            get_video_id_from_data_folder(
                "youtube_data_9SAhwYXG4Uc_2026-02-31_12_00_00"
            )
        )

    def test_accepts_valid_leap_day(self):
        self.assertEqual(
            get_video_id_from_data_folder(
                "youtube_data_9SAhwYXG4Uc_2024-02-29_12_00_00"
            ),
            "9SAhwYXG4Uc",
        )

    def test_rejects_out_of_range_time_components(self):
        for timestamp in ("25_00_00", "12_61_00", "12_00_61"):
            with self.subTest(timestamp=timestamp):
                self.assertIsNone(
                    get_video_id_from_data_folder(
                        "youtube_data_9SAhwYXG4Uc_2026-11-27_{}".format(timestamp)
                    )
                )



class ProcessYoutubeCommentsTests(unittest.TestCase):
    def test_reads_all_thread_pages_and_all_reply_pages_by_parent_id(self):
        inline = make_comment("reply-inline", "inline-preview")
        comments_data = [
            make_thread_page(make_thread("parent-1", [inline])),
            make_thread_page(make_thread("parent-2")),
        ]
        replies_data = [
            {
                "parent_id": "parent-1",
                "raw_responses": [
                    make_reply_page(make_comment("reply-1", "reply-page-1")),
                    make_reply_page(make_comment("reply-2", "reply-page-2")),
                ],
            },
            {
                "parent_id": "parent-2",
                "raw_responses": [
                    make_reply_page(make_comment("reply-3", "reply-page-3")),
                ],
            },
        ]

        result = process_youtube_comments(comments_data, replies_data)

        self.assertEqual([item["id"] for item in result], ["parent-1", "parent-2"])
        self.assertEqual(
            [item["id"] for item in result[0]["replies"]],
            ["reply-1", "reply-2", "reply-inline"],
        )
        self.assertEqual(
            [item["id"] for item in result[1]["replies"]],
            ["reply-3"],
        )
        self.assertIn("reply-inline", [item["id"] for item in result[0]["replies"]])

    def test_uses_inline_replies_when_separate_reply_data_is_missing(self):
        inline = make_comment("reply-inline", "available-inline-reply")
        result = process_youtube_comments(
            [make_thread_page(make_thread("parent-1", [inline]))],
            None,
        )

        self.assertEqual([item["id"] for item in result[0]["replies"]], ["reply-inline"])

    def test_uses_inline_replies_when_reply_record_has_no_items(self):
        inline = make_comment("reply-inline", "available-inline-reply")
        replies_data = [
            {"parent_id": "parent-1", "raw_responses": [make_reply_page()]}
        ]
        result = process_youtube_comments(
            [make_thread_page(make_thread("parent-1", [inline]))],
            replies_data,
        )

        self.assertEqual([item["id"] for item in result[0]["replies"]], ["reply-inline"])

    def test_deduplicates_duplicate_parent_and_reply_ids(self):
        inline_1 = make_comment("inline-1", "inline-preview-1")
        inline_2 = make_comment("inline-2", "inline-preview-2")
        comments_data = [
            make_thread_page(make_thread("parent-1", [inline_1])),
            make_thread_page(make_thread("parent-1", [inline_1, inline_2]), make_thread("parent-2")),
        ]
        replies_data = [
            {"parent_id": "parent-1", "raw_responses": [make_reply_page(make_comment("reply-1", "reply-1"))]},
            {"parent_id": "parent-1", "raw_responses": [make_reply_page(make_comment("reply-1", "duplicate-reply-1"), make_comment("reply-2", "reply-2"))]},
        ]

        with self.assertLogs("main", level="WARNING") as captured:
            result = process_youtube_comments(comments_data, replies_data)

        self.assertEqual([item["id"] for item in result], ["parent-1", "parent-2"])
        self.assertEqual([item["id"] for item in result[0]["replies"]], ["reply-1", "reply-2", "inline-1", "inline-2"])
        self.assertTrue(any("重複ID" in message for message in captured.output))

    def test_deduplicates_inline_reply_id_across_different_parents(self):
        shared_reply = make_comment("shared-inline", "first-parent-copy")
        comments_data = [
            make_thread_page(make_thread("parent-1", [shared_reply])),
            make_thread_page(make_thread("parent-2", [
                make_comment("shared-inline", "second-parent-copy")
            ])),
        ]

        with self.assertLogs("main", level="WARNING") as captured:
            result = process_youtube_comments(comments_data)

        self.assertEqual([item["id"] for item in result[0]["replies"]], ["shared-inline"])
        self.assertEqual(result[0]["replies"][0]["textDisplay"], "first-parent-copy")
        self.assertEqual(result[1]["replies"], [])
        self.assertTrue(any("複数の親コメント" in message or "重複" in message
                            for message in captured.output))

    def test_external_reply_raw_wins_over_different_inline_copy(self):
        inline_copy = make_comment("reply-shared", "inline-different-content")
        comments_data = [
            make_thread_page(make_thread("parent-1")),
            make_thread_page(make_thread("parent-2", [inline_copy])),
        ]
        replies_data = [
            {
                "parent_id": "parent-1",
                "raw_responses": [make_reply_page(
                    make_comment("reply-shared", "external-authoritative-content")
                )],
            }
        ]

        with self.assertLogs("main", level="WARNING") as captured:
            result = process_youtube_comments(comments_data, replies_data)

        self.assertEqual(
            [item["id"] for item in result[0]["replies"]],
            ["reply-shared"],
        )
        self.assertEqual(
            result[0]["replies"][0]["textDisplay"],
            "external-authoritative-content",
        )
        self.assertEqual(result[1]["replies"], [])
        log_output = "\\n".join(captured.output)
        self.assertIn("外部Rawとインライン返信で内容が一致しません", log_output)
        self.assertIn("外部返信Rawですでに採用済み", log_output)

    def test_warns_when_last_saved_raw_page_has_next_page_token(self):
        comments_data = [{"items": [make_thread("parent-1")], "nextPageToken": "more-comments"}]
        replies_data = [{"parent_id": "parent-1", "raw_responses": [{"items": [make_comment("reply-1", "reply-1")], "nextPageToken": "more-replies"}]}]

        with self.assertLogs("main", level="WARNING") as captured:
            process_youtube_comments(comments_data, replies_data)

        log_output = "\n".join(captured.output)
        self.assertIn("最後の親コメントRawページにnextPageToken", log_output)
        self.assertIn("最後の返信RawページにnextPageToken", log_output)
        self.assertIn("取得状態の判定ではありません", log_output)


    def test_warns_when_reply_count_exceeds_available_partial_raw_replies(self):
        inline_replies = [
            make_comment("reply-{}".format(index), "inline-{}".format(index))
            for index in range(1, 6)
        ]
        thread = make_thread("parent-partial", inline_replies)
        thread["snippet"]["totalReplyCount"] = 6
        replies_data = [{
            "parent_id": "parent-partial",
            "raw_responses": [make_reply_page(*inline_replies)],
        }]

        with self.assertLogs("main", level="WARNING") as captured:
            result = process_youtube_comments(
                [make_thread_page(thread)],
                replies_data,
            )

        self.assertEqual(len(result[0]["replies"]), 5)
        self.assertTrue(any("API記録上6件" in message and "表示できる返信は5件" in message
                            for message in captured.output))

    def test_valid_empty_thread_list_is_not_treated_as_missing(self):
        self.assertEqual(process_youtube_comments([]), [])

    def test_rejects_non_list_thread_data(self):
        with self.assertRaises(ValueError):
            process_youtube_comments(None)

    def test_rejects_thread_page_without_items(self):
        with self.assertRaises(ValueError):
            process_youtube_comments([{}])

    def test_rejects_malformed_reply_raw_data(self):
        with self.assertRaises(ValueError):
            process_youtube_comments(
                [make_thread_page(make_thread("parent-1"))],
                [{"parent_id": "parent-1", "raw_responses": [{}]}],
            )


class ExternalReplyCrossParentDedupTests(unittest.TestCase):
    def test_duplicate_external_reply_id_keeps_first_parent_and_warns(self):
        duplicate_reply = make_comment("reply-duplicate", "same-reply")
        comments_data = [
            make_thread_page(make_thread("parent-first")),
            make_thread_page(make_thread("parent-later")),
        ]
        replies_data = [
            {
                "parent_id": "parent-first",
                "raw_responses": [make_reply_page(duplicate_reply)],
            },
            {
                "parent_id": "parent-later",
                "raw_responses": [make_reply_page(duplicate_reply)],
            },
        ]

        with self.assertLogs("main", level="WARNING") as captured:
            result = process_youtube_comments(comments_data, replies_data)

        self.assertEqual(
            [reply["id"] for reply in result[0]["replies"]],
            ["reply-duplicate"],
        )
        self.assertEqual(result[1]["replies"], [])
        self.assertTrue(
            any("先に出現した親 'parent-first'" in message
                and "親 'parent-later' の重複を除外" in message
                for message in captured.output),
            captured.output,
        )


class RawInputFileDiscoveryTests(unittest.TestCase):
    VIDEO_ID = "9SAhwYXG4Uc"

    def make_folder(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.folder_path = os.path.join(
            self.temp_dir.name,
            "youtube_data_{}_2026-11-27_01_46_19".format(self.VIDEO_ID),
        )
        os.makedirs(self.folder_path)
        return self.folder_path

    def add_file(self, filename):
        path = os.path.join(self.folder_path, filename)
        with open(path, "w", encoding="utf-8"):
            pass
        return path

    def tearDown(self):
        if hasattr(self, "temp_dir"):
            self.temp_dir.cleanup()

    def test_uses_folder_id_when_video_info_is_missing(self):
        folder_path = self.make_folder()
        self.add_file("comments_raw_{}.json".format(self.VIDEO_ID))

        paths = main.discover_raw_input_files(folder_path, self.VIDEO_ID)

        self.assertEqual(
            paths["video"],
            os.path.join(folder_path, "video_info_raw_{}.json".format(self.VIDEO_ID)),
        )
        self.assertEqual(
            paths["comments"],
            os.path.join(folder_path, "comments_raw_{}.json".format(self.VIDEO_ID)),
        )

    def test_rejects_multiple_video_info_candidates(self):
        folder_path = self.make_folder()
        self.add_file("video_info_raw_{}.json".format(self.VIDEO_ID))
        self.add_file("video_info_raw_AAAAAAAAAAA.json")

        with self.assertRaisesRegex(main.InputFileValidationError, "複数"):
            main.discover_raw_input_files(folder_path, self.VIDEO_ID)

    def test_rejects_malformed_video_info_filename(self):
        folder_path = self.make_folder()
        self.add_file("video_info_raw_short.json")

        with self.assertRaisesRegex(main.InputFileValidationError, "判定できません"):
            main.discover_raw_input_files(folder_path, self.VIDEO_ID)

    def test_rejects_comments_filename_id_mismatch(self):
        folder_path = self.make_folder()
        self.add_file("comments_raw_AAAAAAAAAAA.json")

        with self.assertRaisesRegex(main.InputFileValidationError, "コメントRaw"):
            main.discover_raw_input_files(folder_path, self.VIDEO_ID)

    def test_rejects_multiple_comments_candidates(self):
        folder_path = self.make_folder()
        self.add_file("comments_raw_{}.json".format(self.VIDEO_ID))
        self.add_file("comments_raw_AAAAAAAAAAA.json")

        with self.assertRaisesRegex(main.InputFileValidationError, "複数"):
            main.discover_raw_input_files(folder_path, self.VIDEO_ID)

    def test_rejects_multiple_channel_info_candidates(self):
        folder_path = self.make_folder()
        self.add_file("channel_info_raw_UCabcdefghijklmnopqrstuv.json")
        self.add_file("channel_info_raw_UCabcdefghijklmnopqrstuw.json")

        with self.assertRaisesRegex(main.InputFileValidationError, "複数"):
            main.discover_raw_input_files(folder_path, self.VIDEO_ID)

    def test_rejects_malformed_channel_info_filename(self):
        folder_path = self.make_folder()
        self.add_file("channel_info_raw_!.json")

        with self.assertRaisesRegex(main.InputFileValidationError, "判定できません"):
            main.discover_raw_input_files(folder_path, self.VIDEO_ID)

    def test_rejects_channel_info_filename_with_invalid_id_length(self):
        folder_path = self.make_folder()
        self.add_file("channel_info_raw_UCshort.json")

        with self.assertRaisesRegex(main.InputFileValidationError, "判定できません"):
            main.discover_raw_input_files(folder_path, self.VIDEO_ID)



class MainFolderProcessingTests(unittest.TestCase):
    VIDEO_ID = "9SAhwYXG4Uc"
    FOLDER_NAME = "youtube_data_9SAhwYXG4Uc_2026-11-27_01_46_19"

    def test_rejects_invalid_folder_name_before_reading_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(main.InputFileValidationError):
                main.generate_from_folder(temp_dir, "default_commentspager_template")

    def test_reports_missing_required_comments_raw(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = os.path.join(temp_dir, self.FOLDER_NAME)
            os.makedirs(folder)
            with self.assertRaisesRegex(RuntimeError, "comments_raw_9SAhwYXG4Uc.json"):
                main.generate_from_folder(folder, "default_commentspager_template")

    def test_generates_even_when_optional_video_and_channel_raw_are_absent(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = os.path.join(temp_dir, self.FOLDER_NAME)
            templates = os.path.join(temp_dir, "templates")
            os.makedirs(folder)
            os.makedirs(os.path.join(templates, "default_commentspager_template"))
            with open(os.path.join(folder, "comments_raw_{}.json".format(self.VIDEO_ID)),
                      "w", encoding="utf-8") as file:
                file.write("[]")
            with open(os.path.join(templates, "default_commentspager_template", "template.html"), "w", encoding="utf-8") as file:
                file.write("template")

            with patch("main.TEMPLATES_DIR", templates):
                with patch("main.generate_html_page", return_value=os.path.join(folder, "index.html")) as render:
                    with patch("main.sync_static_files") as sync_static:
                        with self.assertLogs("main", level="WARNING") as captured:
                            output = main.generate_from_folder(folder, "default_commentspager_template")

            self.assertEqual(output, os.path.join(folder, "index.html"))
            sync_static.assert_called_once_with(
                os.path.join(templates, "default_commentspager_template", "static"),
                os.path.join(folder, "static"),
            )
            self.assertTrue(any("動画情報の保存データがありません" in line for line in captured.output))
            self.assertTrue(any("チャンネル情報の保存データがありません" in line for line in captured.output))
            render.assert_called_once()



    def test_invalid_video_json_and_empty_channel_items_are_reported(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = os.path.join(temp_dir, self.FOLDER_NAME)
            templates = os.path.join(temp_dir, "templates")
            os.makedirs(folder)
            os.makedirs(os.path.join(templates, "default_commentspager_template"))
            with open(os.path.join(folder, "comments_raw_{}.json".format(self.VIDEO_ID)),
                      "w", encoding="utf-8") as file:
                file.write("[]")
            with open(os.path.join(folder, "video_info_raw_{}.json".format(self.VIDEO_ID)),
                      "w", encoding="utf-8") as file:
                file.write("{invalid")
            with open(os.path.join(folder, "channel_info_raw_UCabcdefghijklmnopqrstuv.json"),
                      "w", encoding="utf-8") as file:
                file.write('{"items": []}')
            with open(os.path.join(templates, "default_commentspager_template", "template.html"), "w", encoding="utf-8") as file:
                file.write("template")

            warning_collector = gui.WarningCollector()
            warning_collector.setFormatter(
                logging.Formatter("[%(levelname)s] %(message)s")
            )
            try:
                with patch("main.TEMPLATES_DIR", templates):
                    with patch("main.generate_html_page", return_value=os.path.join(folder, "index.html")) as render:
                        with patch("main.sync_static_files"):
                            with self.assertLogs("main", level="WARNING") as captured:
                                # assertLogs temporarily replaces logger handlers.
                                # Attach the GUI collector after it has entered.
                                main.logger.addHandler(warning_collector)
                                output = main.generate_from_folder(folder, "default_commentspager_template")
            finally:
                main.logger.removeHandler(warning_collector)
                warning_collector.close()

            self.assertEqual(output, os.path.join(folder, "index.html"))
            self.assertTrue(any("JSONDecodeError" in line for line in captured.output))
            self.assertTrue(any("itemsがリストではありません" in line for line in captured.output))
            self.assertTrue(
                any("動画情報RawのJSONを利用できません" in message
                    for message in warning_collector.messages),
                warning_collector.messages,
            )
            kwargs = render.call_args.kwargs
            self.assertTrue(kwargs["video_metadata_error"])
            self.assertFalse(kwargs["video_metadata_empty"])
            self.assertFalse(kwargs["channel_metadata_error"])
            self.assertTrue(kwargs["channel_metadata_empty"])
class TemplateDiscoveryTests(unittest.TestCase):
    VIDEO_ID = "9SAhwYXG4Uc"
    FOLDER_NAME = "youtube_data_9SAhwYXG4Uc_2026-11-27_01_46_19"

    def test_discovers_only_valid_template_bundles_in_sorted_order(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            for name in ("z_commentspager_template", "default_commentspager_template"):
                bundle = os.path.join(temp_dir, name)
                os.makedirs(bundle)
                with open(os.path.join(bundle, "template.html"), "w", encoding="utf-8") as file:
                    file.write("")
            os.makedirs(os.path.join(temp_dir, "missing_commentspager_template"))
            with open(os.path.join(temp_dir, "legacy.html"), "w", encoding="utf-8") as file:
                file.write("")
            with patch("main.TEMPLATES_DIR", temp_dir):
                self.assertEqual(
                    main.discover_template_names(),
                    ["default_commentspager_template", "z_commentspager_template"]
                )

    def test_html_generation_failure_is_reported_to_gui_caller(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = os.path.join(temp_dir, self.FOLDER_NAME)
            templates = os.path.join(temp_dir, "templates")
            os.makedirs(folder)
            os.makedirs(os.path.join(templates, "default_commentspager_template"))
            with open(os.path.join(folder, "comments_raw_{}.json".format(self.VIDEO_ID)),
                      "w", encoding="utf-8") as file:
                file.write("[]")
            with open(os.path.join(templates, "default_commentspager_template", "template.html"), "w", encoding="utf-8") as file:
                file.write("template")
            with patch("main.TEMPLATES_DIR", templates):
                with patch("main.generate_html_page", return_value=None):
                    with self.assertRaisesRegex(RuntimeError, "HTMLページの生成に失敗"):
                        main.generate_from_folder(folder, "default_commentspager_template")


class StandardTemplateMissingMetadataTests(unittest.TestCase):
    def test_missing_raw_files_show_explicit_messages(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = main.generate_html_page(
                {"items": []}, [], {"items": []},
                template_name="default_commentspager_template",
                output_dir=temp_dir,
                video_metadata_missing=True,
                channel_metadata_missing=True,
            )
            self.assertIsNotNone(output)
            with open(output, "r", encoding="utf-8") as file:
                rendered = file.read()
            self.assertIn("動画情報の保存データがありません", rendered)
            self.assertIn("チャンネル情報の保存データがありません", rendered)

    def test_missing_video_fields_use_placeholders(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = {"items": [{"snippet": {}}]}
            output = main.generate_html_page(
                video, [], {"items": []},
                template_name="default_commentspager_template",
                output_dir=temp_dir,
            )
            self.assertIsNotNone(output)
            with open(output, "r", encoding="utf-8") as file:
                rendered = file.read()
            self.assertIn("動画タイトルがありません", rendered)
            self.assertIn("動画説明がありません", rendered)
            self.assertIn("公開日時がありません", rendered)

    def test_empty_and_invalid_metadata_have_visible_status(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = main.generate_html_page(
                {"items": []}, [], {"items": []},
                template_name="default_commentspager_template",
                output_dir=temp_dir,
                video_metadata_error=True,
                channel_metadata_empty=True,
            )
            self.assertIsNotNone(output)
            with open(output, "r", encoding="utf-8") as file:
                rendered = file.read()
            self.assertIn("動画情報の読み込みに失敗しました", rendered)
            self.assertIn("チャンネル情報の項目がありません", rendered)

    def test_channel_item_without_snippet_shows_placeholder(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = main.generate_html_page(
                {"items": []}, [], {"items": [{}]},
                template_name="default_commentspager_template",
                output_dir=temp_dir,
            )
            self.assertIsNotNone(output)
            with open(output, "r", encoding="utf-8") as file:
                rendered = file.read()
            self.assertIn("チャンネル名がありません", rendered)


class GuiWarningHandlingTests(unittest.TestCase):
    def test_mixed_folder_and_file_drop_warns_about_ignored_item(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = os.path.join(temp_dir, "raw-folder")
            os.makedirs(folder)
            dropped_file = os.path.join(temp_dir, "ignored.txt")
            with open(dropped_file, "w", encoding="utf-8") as file:
                file.write("ignored")

            app = gui.PagerApplication.__new__(gui.PagerApplication)
            app.root = Mock()
            app.root.tk.splitlist.return_value = [folder, dropped_file]
            app.folder_var = Mock()
            app.status_var = Mock()
            app.status_var.get.return_value = "選択: {}".format(folder)

            with patch("gui.messagebox.showwarning") as warning:
                result = app.handle_drop(SimpleNamespace(data="drop-data"))

            self.assertEqual(result, "break")
            app.folder_var.set.assert_called_once_with(folder)
            warning.assert_called_once()
            self.assertIn("ignored.txt", warning.call_args.args[1])

    def test_generation_warning_is_shown_even_when_html_is_created(self):
        with tempfile.TemporaryDirectory() as folder:
            app = gui.PagerApplication.__new__(gui.PagerApplication)
            app.root = Mock()
            app.folder_var = Mock()
            app.folder_var.get.return_value = folder
            app.template_var = Mock()
            app.template_var.get.return_value = "default_commentspager_template"
            app.generate_button = Mock()
            app.status_var = Mock()

            def generate_with_warning(*args):
                gui.pager.logger.warning("動画情報Rawの読み込みに失敗しました")
                return os.path.join(folder, "index.html")

            with patch("gui.pager.generate_from_folder", side_effect=generate_with_warning):
                with patch("gui.messagebox.showwarning") as warning:
                    with patch("gui.messagebox.showinfo") as info:
                        app.generate_html()

            warning.assert_called_once()
            info.assert_not_called()
            self.assertIn("警告あり", app.status_var.set.call_args.args[0])


class MainHtmlEscapingTests(unittest.TestCase):
    def _render(self, video_description, comment_text):
        with tempfile.TemporaryDirectory() as temp_dir:
            templates_dir = os.path.join(temp_dir, "templates")
            os.makedirs(os.path.join(templates_dir, "default_commentspager_template"))
            template_path = os.path.join(templates_dir, "default_commentspager_template", "template.html")
            with open(template_path, "w", encoding="utf-8") as file:
                file.write(
                    "{{ video.snippet.title }}|"
                    "{{ video.snippet.description }}|"
                    "{{ comments[0].textDisplay }}"
                )
            video = {
                "items": [{
                    "snippet": {
                        "title": '<script>alert("title")</script>',
                        "description": video_description,
                    }
                }]
            }
            comments = [{"textDisplay": comment_text}]
            with patch("main.TEMPLATES_DIR", templates_dir):
                output_path = main.generate_html_page(
                    video, comments, {}, output_dir=temp_dir
                )
            self.assertIsNotNone(output_path)
            with open(output_path, "r", encoding="utf-8") as file:
                return file.read(), video

    def test_escapes_video_and_comment_text_as_html(self):
        rendered, _ = self._render(
            '<script>alert("description")</script> & < >',
            '<img src=x onerror="alert(1)"> &',
        )
        self.assertNotIn("<script>", rendered)
        self.assertNotIn("<img", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("&lt;img", rendered)
        self.assertIn("&amp;", rendered)
        self.assertIn("&lt; &gt;", rendered)

    def test_preserves_description_newlines_without_mutating_input(self):
        description = "first line\nsecond line"
        rendered, video = self._render(description, "comment")
        self.assertIn("first line\nsecond line", rendered)
        self.assertEqual(video["items"][0]["snippet"]["description"], description)
        self.assertNotIn("<br>", rendered)

    def test_escapes_quotes_in_text_context(self):
        rendered, _ = self._render('say "hello" and \'goodbye\'', "comment")
        self.assertIn("&#34;", rendered)
        self.assertIn("&#39;", rendered)


if __name__ == "__main__":
    unittest.main()

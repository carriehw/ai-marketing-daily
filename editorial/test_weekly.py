"""Weekly rules strengthen publication; historical daily fixtures remain valid."""
import copy
import json
from pathlib import Path
import unittest

from edition_packet import validate
from release_state import receipt_errors, sha

ROOT = Path(__file__).resolve().parents[1]


class WeeklyControls(unittest.TestCase):
    def setUp(self):
        self.packet = json.loads((ROOT / "editorial/editions/2026-11-30.json").read_text())

    def test_complete_weekly_packet_passes(self):
        self.assertEqual(validate(self.packet, "2026-11-30"), [])

    def test_ten_and_fourteen_are_both_rejected(self):
        for count in (10, 14):
            packet=copy.deepcopy(self.packet)
            for obj, key in ((packet["data"], "items"), (packet["evidence"], "stories"),
                             (packet["localization_review"], "items")):
                obj[key]=obj[key][:count]
            self.assertTrue(validate(packet, "2026-11-30"))

    def test_legacy_floor_cannot_approve_weekly(self):
        self.packet["evidence"]["coverage_floor"]=10
        self.assertTrue(validate(self.packet, "2026-11-30"))

    def test_wrong_week_is_rejected(self):
        self.packet["data"]["coverage_start"]="2026-11-22"
        self.assertTrue(validate(self.packet, "2026-11-30"))

    def test_non_monday_is_rejected(self):
        for obj, key in ((self.packet, "edition_date_hkt"), (self.packet["data"], "date"),
                         (self.packet["evidence"], "edition_date_hkt"),
                         (self.packet["localization_review"], "edition_date")):
            obj[key]="2026-12-01"
        self.assertTrue(validate(self.packet, "2026-12-01"))

    def test_stale_source_does_not_fill_week(self):
        self.packet["evidence"]["stories"][0]["first_published_date"]="2026-11-22"
        self.assertTrue(validate(self.packet, "2026-11-30"))

    def test_unlabelled_or_missing_inference_fails(self):
        self.packet["data"]["weekly_takeaways"][0]["title_en"]="A fact"
        self.assertTrue(validate(self.packet, "2026-11-30"))
        self.packet["data"]["weekly_takeaways"]=[]
        self.assertTrue(validate(self.packet, "2026-11-30"))

    def test_receipt_needs_actual_newsletter_and_locale_counts(self):
        data=self.packet["data"]
        evidence=(json.dumps(self.packet["evidence"],ensure_ascii=False,indent=2)+"\n").encode()
        receipt={"status":"PUBLISHED & VERIFIED", "edition_date_hkt":data["date"],
                 "published_story_count":len(data["items"]),
                 "data_sha256":sha((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode()),
                 "deployed_evidence_sha256":sha(evidence),
                 "language_article_counts":{lang:15 for lang in ("en", "zh-hant", "zh-hans")},
                 "newsletter_full_story_count":15}
        self.assertEqual(receipt_errors(receipt,data,evidence), [])
        receipt["newsletter_full_story_count"]=6
        self.assertTrue(receipt_errors(receipt,data,evidence))
        receipt["newsletter_full_story_count"]=15
        receipt["language_article_counts"]["zh-hans"]=10
        self.assertTrue(receipt_errors(receipt,data,evidence))


if __name__ == "__main__":
    unittest.main()

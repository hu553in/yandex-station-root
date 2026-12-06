import json
import tempfile
import unittest
from pathlib import Path

import firmware_offer

MANIFEST = Path(__file__).resolve().parent / "firmware/update_manifest.json"
FACTORY_QUERY_VERSION = "0.17.1.32.1145264292.20211203.factory-3.FACTORY.factory"
FACTORY_SHORT_VERSION = "0.17.1.32.1145264292.20211203.factory-3"
TARGET_VERSION = "0.369.1.46.4778262943.20261013.299"
NEWER_VERSION = "0.378.1.13.4902354484.20261130.308"


class VersionPartsTest(unittest.TestCase):
    def test_orders_factory_versions_before_release_and_rejects_invalid_strings(self):
        self.assertEqual(
            firmware_offer.version_parts(FACTORY_QUERY_VERSION),
            firmware_offer.version_parts(FACTORY_SHORT_VERSION),
        )
        self.assertLess(
            firmware_offer.version_parts(FACTORY_QUERY_VERSION),
            firmware_offer.version_parts(TARGET_VERSION),
        )
        self.assertLess(
            firmware_offer.version_parts(TARGET_VERSION),
            firmware_offer.version_parts(NEWER_VERSION),
        )
        for bad in ("", "0.369.1.46", "0.17.1.32.1145264292.20211203.factory-3.EXTRA"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                firmware_offer.version_parts(bad)


class FirmwareOfferTest(unittest.TestCase):
    def make_offer(self, directory, target="192.168.1.50", device_id="dev123"):
        receipt = Path(directory) / "offer_receipt.json"
        offer = firmware_offer.FirmwareOffer(MANIFEST, receipt, target, device_id, "yandexmini_2")
        return offer, receipt

    def test_repeats_offer_until_target_version_is_reached_then_seals_receipt(self):
        with tempfile.TemporaryDirectory() as name:
            offer, receipt = self.make_offer(name)
            offer.arm()

            content, reason = offer.check(FACTORY_QUERY_VERSION)
            self.assertEqual((content, reason), (offer.content, "offer_reserved"))
            self.assertEqual(json.loads(receipt.read_text())["phase"], "offering")

            # Station ignores pre-binding offer, downloads ZIP, then re-checks before installing.
            for poll_version in (FACTORY_QUERY_VERSION, FACTORY_SHORT_VERSION):
                self.assertEqual(offer.check(poll_version), (offer.content, "offer_repeated"))

            # Missing or malformed versions during an active offer fail closed without sealing it.
            self.assertEqual(offer.check(""), (firmware_offer.NO_UPDATE, "missing_version"))
            self.assertEqual(offer.check("bad"), (firmware_offer.NO_UPDATE, "invalid_version"))
            self.assertEqual(offer.check(FACTORY_QUERY_VERSION), (offer.content, "offer_repeated"))

            # Once the Station reports the target build, seal the receipt permanently.
            self.assertEqual(
                offer.check(TARGET_VERSION), (firmware_offer.NO_UPDATE, "target_reached")
            )
            saved = json.loads(receipt.read_text())
            self.assertEqual(saved["phase"], "spent")
            self.assertEqual(saved["reason"], "target_reached")

            # Restarting the proxy or resetting the Station again will not re-serve the offer.
            restarted, _ = self.make_offer(name)
            self.assertEqual(
                restarted.check(FACTORY_QUERY_VERSION), (firmware_offer.NO_UPDATE, "already_spent")
            )

    def test_seals_immediately_when_station_is_already_current_or_newer(self):
        for observed in (TARGET_VERSION, NEWER_VERSION):
            with self.subTest(observed=observed), tempfile.TemporaryDirectory() as name:
                offer, receipt = self.make_offer(name)
                offer.arm()
                self.assertEqual(
                    offer.check(observed), (firmware_offer.NO_UPDATE, "already_current_or_newer")
                )
                self.assertEqual(json.loads(receipt.read_text())["phase"], "spent")
                self.assertEqual(
                    offer.check(FACTORY_QUERY_VERSION), (firmware_offer.NO_UPDATE, "already_spent")
                )

    def test_stays_one_shot_when_first_check_has_no_version(self):
        with tempfile.TemporaryDirectory() as name:
            offer, receipt = self.make_offer(name)
            offer.arm()
            self.assertEqual(offer.check(""), (offer.content, "offer_reserved"))
            self.assertEqual(json.loads(receipt.read_text())["phase"], "spent")
            self.assertEqual(
                offer.check(FACTORY_QUERY_VERSION), (firmware_offer.NO_UPDATE, "already_spent")
            )

    def test_rejects_mismatched_binding_and_missing_receipt(self):
        with tempfile.TemporaryDirectory() as name:
            offer, _ = self.make_offer(name)
            self.assertEqual(
                offer.check(FACTORY_QUERY_VERSION),
                (firmware_offer.NO_UPDATE, "receipt_unavailable"),
            )
            offer.arm()
            other_ip, _ = self.make_offer(name, target="192.168.1.99")
            self.assertEqual(
                other_ip.check(FACTORY_QUERY_VERSION), (firmware_offer.NO_UPDATE, "invalid_receipt")
            )


if __name__ == "__main__":
    unittest.main()

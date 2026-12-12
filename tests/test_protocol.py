import unittest

from v9protray.protocol import (
    BATTERY_REQUEST,
    BatteryReport,
    declares_battery_collection,
)


def reply(percent: int, status: int) -> bytes:
    return bytes([0x55, 0x65, percent, status]) + bytes(60)


class BatteryParsingTests(unittest.TestCase):
    def test_parses_discharging_reply(self):
        report = BatteryReport.from_report(reply(70, 2))

        self.assertIsNotNone(report)
        self.assertEqual(report.percent, 70)
        self.assertTrue(report.asleep is False)
        self.assertTrue(report.charging is False)
        self.assertTrue(report.full is False)
        self.assertEqual(report.raw_status, 2)

    def test_parses_charging_and_full(self):
        charging = BatteryReport.from_report(reply(55, 3))
        full = BatteryReport.from_report(reply(100, 4))

        self.assertTrue(charging.charging)
        self.assertFalse(charging.full)
        self.assertTrue(full.charging)
        self.assertTrue(full.full)

    def test_parses_asleep(self):
        report = BatteryReport.from_report(reply(0, 26))

        self.assertIsNotNone(report)
        self.assertTrue(report.asleep)
        self.assertFalse(report.charging)

    def test_rejects_invalid_replies(self):
        for data in (
            b"",
            bytes([0x55, 0x65, 70]),
            bytes([0x54, 0x65, 70, 2]) + bytes(60),
            bytes([0x55, 0x64, 70, 2]) + bytes(60),
            reply(101, 2),
        ):
            with self.subTest(data=data[:8]):
                self.assertIsNone(BatteryReport.from_report(data))

    def test_request_has_report_id_command_and_argument(self):
        self.assertEqual(len(BATTERY_REQUEST), 64)
        self.assertEqual(BATTERY_REQUEST[:3], bytes([0x55, 0x65, 0x01]))
        self.assertEqual(BATTERY_REQUEST[3:], bytes(61))


class DescriptorTests(unittest.TestCase):
    def test_detects_verified_v9_pro_descriptor(self):
        descriptor = bytes.fromhex(
            "06 90 ff 09 01 a1 01 85 55 09 03 15 00 26 ff 00 "
            "75 08 95 3f 82 02 01 c0"
        )

        self.assertTrue(declares_battery_collection(descriptor))

    def test_rejects_descriptor_without_battery_collection(self):
        descriptor = bytes.fromhex(
            "06 22 ff 09 01 a1 01 85 aa 09 03 15 00 26 ff 00 "
            "75 08 95 3f b2 02 01 c0"
        )

        self.assertFalse(declares_battery_collection(descriptor))


if __name__ == "__main__":
    unittest.main()

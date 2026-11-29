import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from fastapi.middleware.cors import CORSMiddleware

from app import (
    app,
    AlertRequest,
    GuardianRequest,
    base_risk,
    calculate_live_risk,
    create_alert,
    dispatch_alert,
    add_guardian,
    district_collection,
    initialize_database,
    resolve_district_path,
    find_nearest_district,
    haversine_km,
    risk_level,
    send_textbee,
)


class RiskCalculationTests(unittest.TestCase):
    def test_audio_contribution_is_added_and_capped(self):
        self.assertEqual(calculate_live_risk(12.5, 0.6), 30.5)
        self.assertEqual(calculate_live_risk(90, 0.92), 100)

    def test_risk_levels_follow_score_thresholds(self):
        self.assertEqual(risk_level(34.99), "LOW")
        self.assertEqual(risk_level(35), "MEDIUM")
        self.assertEqual(risk_level(60), "HIGH")
        self.assertEqual(risk_level(80), "CRITICAL")

    def test_base_risk_falls_back_to_historical_severity(self):
        self.assertEqual(base_risk({"historical_severity": 0.51}), 51)


class DispatchTests(unittest.TestCase):
    @patch("app.send_textbee")
    @patch("app.generate_message")
    def test_demo_alert_skips_llm_and_sms(self, generate_message, send_textbee):
        result = dispatch_alert(
            {"event_type": "Screaming", "district": "Delhi"},
            demo_mode=True,
        )

        generate_message.assert_not_called()
        send_textbee.assert_not_called()
        self.assertEqual(result["llm_status"], "skipped_demo")
        self.assertEqual(result["sms_status"], "skipped_demo")
        self.assertFalse(result["sms_sent"])
        self.assertIn("TEST", result["message"])

    @patch("app.generate_message")
    @patch("app.send_textbee")
    def test_demo_sms_only_targets_separately_configured_number(self, send_textbee, generate_message):
        send_textbee.return_value = ("accepted", True, None)
        alert = {"event_type": "Screaming", "district": "Delhi"}
        with patch.dict(
            os.environ,
            {"DEMO_SMS_TEST_NUMBER": "+919876543210"},
            clear=True,
        ):
            result = dispatch_alert(alert, demo_mode=True, demo_sms=True)

        send_textbee.assert_called_once_with(
            unittest.mock.ANY,
            ["+919876543210"],
        )
        generate_message.assert_not_called()
        self.assertEqual(result["sms_status"], "accepted")
        self.assertTrue(result["sms_sent"])

    @patch("app.send_textbee")
    def test_demo_sms_is_not_sent_without_test_number(self, send_textbee):
        with patch.dict(os.environ, {}, clear=True):
            result = dispatch_alert(
                {"event_type": "Screaming", "district": "Delhi"},
                demo_mode=True,
                demo_sms=True,
            )

        send_textbee.assert_not_called()
        self.assertEqual(result["sms_status"], "not_configured")
        self.assertFalse(result["sms_sent"])

    @patch("app.requests.post")
    def test_textbee_uses_documented_environment_variable_names(self, post):
        post.return_value = Mock(ok=True)
        with patch.dict(
            "os.environ",
            {
                "TEXTBEE_API_KEY": "test-key",
                "TEXTBEE_DEVICE_ID": "test-device",
            },
            clear=True,
        ):
            result = send_textbee("test message", ["+919876543210"])

        self.assertEqual(result, ("accepted", True, None))
        post.assert_called_once()
        self.assertEqual(post.call_args.args[0].rsplit("/", 2)[-2], "test-device")


class ApiTests(unittest.TestCase):
    def test_demo_alert_returns_direct_alert_without_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"GUARDIANS_DB_PATH": os.path.join(directory, "test.db")}):
                initialize_database()
                longitude, latitude = district_collection()["features"][0]["geometry"]["coordinates"]
                alert = create_alert(
                    AlertRequest(
                        latitude=latitude,
                        longitude=longitude,
                        audio_confidence=0.92,
                        event_type="Screaming",
                        demo_mode=True,
                    )
                )

        self.assertTrue(alert["demo_mode"])
        self.assertIn("live_risk", alert)
        self.assertEqual(alert["llm_status"], "skipped_demo")
        self.assertEqual(alert["sms_status"], "skipped_demo")
        self.assertFalse(alert["sms_sent"])

    def test_cors_allows_sandboxed_iframe_origin(self):
        middleware = next(item for item in app.user_middleware if item.cls is CORSMiddleware)
        self.assertIn("null", middleware.kwargs["allow_origins"])

    def test_live_alert_dispatches_to_saved_guardians(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"GUARDIANS_DB_PATH": os.path.join(directory, "test.db")}):
                initialize_database()
                guardian = add_guardian(GuardianRequest(phone="+919876543210"))
                with patch("app.generate_message", return_value=("SOS test", "generated", None)):
                    with patch("app.send_textbee", return_value=("accepted", True, None)) as send_textbee:
                        longitude, latitude = district_collection()["features"][0]["geometry"]["coordinates"]
                        alert = create_alert(
                            AlertRequest(
                                latitude=latitude,
                                longitude=longitude,
                                audio_confidence=0.92,
                                event_type="Screaming",
                            )
                        )

        send_textbee.assert_called_once_with("SOS test", [guardian["phone"]])
        self.assertEqual(alert["sms_status"], "accepted")
        self.assertFalse(alert["demo_mode"])

    def test_low_confidence_live_alert_is_rejected_before_dispatch(self):
        from fastapi import HTTPException

        with patch("app.send_textbee") as send_textbee:
            with self.assertRaises(HTTPException) as raised:
                create_alert(
                    AlertRequest(
                        latitude=28.6,
                        longitude=77.2,
                        audio_confidence=0.59,
                        event_type="Screaming",
                    )
                )

        self.assertEqual(raised.exception.status_code, 422)
        send_textbee.assert_not_called()


class LocationTests(unittest.TestCase):
    def test_default_district_path_uses_existing_project_data(self):
        path = resolve_district_path()
        self.assertTrue(path.is_file())
        self.assertEqual(path.name, "district_map_data.json")

    def test_haversine_returns_zero_for_same_point(self):
        self.assertAlmostEqual(haversine_km(28.6, 77.2, 28.6, 77.2), 0)

    def test_nearest_district_uses_geojson_longitude_latitude_order(self):
        features = [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [77.2, 28.6]},
                "properties": {"district": "Delhi"},
            },
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [72.8, 19.0]},
                "properties": {"district": "Mumbai"},
            },
        ]
        feature, distance = find_nearest_district(28.61, 77.21, features)
        self.assertEqual(feature["properties"]["district"], "Delhi")
        self.assertLess(distance, 2)


if __name__ == "__main__":
    unittest.main()

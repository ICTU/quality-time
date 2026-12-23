"""Test measurement collection."""

import unittest
from datetime import datetime, timedelta
from typing import Any, cast

import mongomock
from dateutil.tz import tzlocal

from database.measurements import create_measurement

from shared_test_code.fixtures import METRIC_ID, METRIC_ID2, REPORT_ID, SOURCE_ID, SOURCE_ID2, SUBJECT_ID

from tests.fixtures import create_report


class MeasurementsTestCase(unittest.TestCase):
    """Base class for unit tests of the measurements collection."""

    def setUp(self) -> None:
        """Set up fixtures."""
        self.client: mongomock.MongoClient = mongomock.MongoClient()
        self.database = self.client["quality_time_db"]

    def measurement_data(  # noqa: PLR0913
        self,
        *,
        first_seen: str = "2023-07-18",
        source_parameter_hash: str = "hash",
        metric_uuid: str = METRIC_ID,
        source_uuid: str = SOURCE_ID,
        start: str = "2023-07-19T16:50:47+00:000",
        entity_keys: tuple[str, ...] = ("1",),
        connection_error: str | None = None,
    ) -> dict:
        """Create the measurement data."""
        source: dict[str, Any] = {
            "type": "sonarqube",
            "source_uuid": source_uuid,
            "name": "Source",
            "parameters": {"url": "https://url", "password": "password"},  # nosec
            "parse_error": None,
            "connection_error": connection_error,
            "value": None if connection_error else str(len(entity_keys)),
            "total": "100",
        }
        if not connection_error:
            source["entities"] = [{"key": key, "first_seen": first_seen} for key in entity_keys]
        measurement_data = {
            "start": start,
            "end": start,
            "has_error": bool(connection_error),
            "sources": [source],
            "metric_uuid": metric_uuid,
            "report_uuid": REPORT_ID,
        }
        if source_parameter_hash:
            measurement_data["source_parameter_hash"] = source_parameter_hash
        return measurement_data


class TestMeasurements(MeasurementsTestCase):
    """Unit tests for the measurements collection."""

    def test_create_measurement_without_latest_measurement(self):
        """Test that create_measurement without a latest measurement inserts a new measurement."""
        self.database["reports"].insert_one(create_report(report_uuid=REPORT_ID))
        create_measurement(self.database, self.measurement_data())
        self.assertEqual(1, len(list(self.database.measurements.find())))

    def test_create_measurement_with_latest_measurement(self):
        """Test that create_measurement with a latest measurement inserts a new measurement."""
        self.database["reports"].insert_one(create_report(report_uuid=REPORT_ID))
        self.database["measurements"].insert_one(
            {
                "metric_uuid": METRIC_ID,
                "sources": [
                    {"source_uuid": SOURCE_ID, "parse_error": None, "connection_error": None, "value": "42"},
                ],
            },
        )
        create_measurement(self.database, self.measurement_data())
        self.assertEqual(2, len(list(self.database.measurements.find())))

    def test_create_measurement_with_no_latest_metric(self):
        """Test that create_measurement does not insert new measurement when the metric does not exist."""
        create_measurement(self.database, self.measurement_data())
        self.assertEqual(0, len(list(self.database.measurements.find())))

    def test_create_measurement_without_source(self):
        """Test that a new measurement is not created if the sources used for the measurement no longer exist."""
        report = create_report(report_uuid=REPORT_ID)
        del report["subjects"][SUBJECT_ID]["metrics"][METRIC_ID]["sources"][SOURCE_ID]
        self.database["reports"].insert_one(report)
        create_measurement(self.database, self.measurement_data())
        self.assertEqual(0, len(list(self.database.measurements.find())))

    def test_create_measurement_when_its_equal(self):
        """Test that create_measurement with equal measurement does not insert new measurement."""
        self.database["reports"].insert_one(create_report(report_uuid=REPORT_ID))
        create_measurement(self.database, self.measurement_data())
        create_measurement(self.database, self.measurement_data())
        self.assertEqual(1, len(list(self.database.measurements.find())))

    def test_create_measurement_with_changed_source_parameter(self):
        """Test that create_measurement create a new measurement if the source parameters changed."""
        self.database["reports"].insert_one(create_report(report_uuid=REPORT_ID))
        create_measurement(self.database, self.measurement_data())
        create_measurement(self.database, self.measurement_data(source_parameter_hash="new hash"))
        self.assertEqual(2, len(list(self.database.measurements.find())))

    def test_copy_first_seen_timestamps(self):
        """Test that the first seen timestamps are copied from the latest successful measurement."""
        self.database["reports"].insert_one(create_report(report_uuid=REPORT_ID))
        create_measurement(self.database, self.measurement_data())
        create_measurement(self.database, self.measurement_data(first_seen="2023-07-19"))
        self.assertEqual(
            "2023-07-18",
            next(self.database.measurements.find())["sources"][0]["entities"][0]["first_seen"],
        )

    def test_create_measurement_after_measurement_was_requested(self):
        """Test that a new measurement is added after a measurement request, even if the measurement is unchanged."""
        self.database["reports"].insert_one(create_report(report_uuid=REPORT_ID))
        create_measurement(self.database, self.measurement_data())
        self.database["reports"].update_one({"report_uuid": REPORT_ID}, {"$set": {"last": False}})
        self.database["reports"].insert_one(create_report(report_uuid=REPORT_ID, measurement_requested="3000-01-01"))
        create_measurement(self.database, self.measurement_data())
        self.assertEqual(2, len(list(self.database.measurements.find())))

    def test_create_measurement_for_copied_metric(self):
        """Test that the entity user data are copied from the original measurement."""
        report = create_report(report_uuid=REPORT_ID)
        report["subjects"][SUBJECT_ID]["metrics"][METRIC_ID2] = {
            "type": "dependencies",
            "copied_from": METRIC_ID,
            "sources": {SOURCE_ID2: {"type": "pip", "copied_from": SOURCE_ID}},
        }
        self.database["reports"].insert_one(report)
        entity_user_data = {"1": {"status": "false_positive", "status_end_date": "2026-03-10"}}
        self.database["measurements"].insert_one(
            {
                "report_uuid": REPORT_ID,
                "metric_uuid": METRIC_ID,
                "sources": [
                    {
                        "source_uuid": SOURCE_ID,
                        "parse_error": None,
                        "connection_error": None,
                        "value": "42",
                        "entities": [{"key": "1"}],
                        "entity_user_data": entity_user_data,
                    },
                ],
            },
        )
        create_measurement(self.database, self.measurement_data(metric_uuid=METRIC_ID2, source_uuid=SOURCE_ID2))
        inserted_measurement = self.database.measurements.find_one(filter={"metric_uuid": METRIC_ID2})
        # The copied entity user data also has the exclusion attributes, translated from the status attributes
        expected_entity_user_data = {
            "1": {
                "excluded": True,
                "exclusion_end_date": "2026-03-10",
                "status": "false_positive",
                "status_end_date": "2026-03-10",
            },
        }
        self.assertEqual(expected_entity_user_data, cast(dict, inserted_measurement)["sources"][0]["entity_user_data"])

    def test_create_measurement_for_copied_metric_without_measurement(self):
        """Test that the entity user data are not copied from the original measurement if it has no measurements."""
        report = create_report(report_uuid=REPORT_ID)
        report["subjects"][SUBJECT_ID]["metrics"][METRIC_ID2] = {
            "type": "dependencies",
            "copied_from": METRIC_ID,
            "sources": {SOURCE_ID2: {"type": "pip", "copied_from": SOURCE_ID}},
        }
        self.database["reports"].insert_one(report)
        create_measurement(self.database, self.measurement_data(metric_uuid=METRIC_ID2, source_uuid=SOURCE_ID2))
        inserted_measurement = self.database.measurements.find_one(filter={"metric_uuid": METRIC_ID2})
        self.assertNotIn("entity_user_data", cast(dict, inserted_measurement)["sources"][0])

    def test_create_measurement_for_copied_metric_without_origin(self):
        """Test that the entity user data are not copied if the original metric was deleted."""
        report = create_report(report_uuid=REPORT_ID)
        report["subjects"][SUBJECT_ID]["metrics"][METRIC_ID2] = {
            "type": "dependencies",
            "copied_from": METRIC_ID,
            "sources": {SOURCE_ID2: {"type": "pip", "copied_from": SOURCE_ID}},
        }
        del report["subjects"][SUBJECT_ID]["metrics"][METRIC_ID]
        self.database["reports"].insert_one(report)
        create_measurement(self.database, self.measurement_data(metric_uuid=METRIC_ID2, source_uuid=SOURCE_ID2))
        inserted_measurement = self.database.measurements.find_one(filter={"metric_uuid": METRIC_ID2})
        self.assertNotIn("entity_user_data", cast(dict, inserted_measurement)["sources"][0])


class TestTemporarySuppression(MeasurementsTestCase):
    """Unit tests for temporarily suppressing new entities when creating measurements."""

    def setUp(self) -> None:
        """Extend to add a report with a source that temporarily suppresses new entities."""
        super().setUp()
        self.report = create_report(report_uuid=REPORT_ID)
        self.source = self.report["subjects"][SUBJECT_ID]["metrics"][METRIC_ID]["sources"][SOURCE_ID]
        self.source["parameters"]["temporary_suppression"] = "7"

    def create_measurements(self, *measurement_data: dict) -> dict:
        """Create the measurements and return the source of the latest measurement."""
        self.database["reports"].insert_one(self.report)
        for data in measurement_data:
            create_measurement(self.database, data)
        latest = self.database.measurements.find_one(filter={"metric_uuid": METRIC_ID}, sort=[("start", -1)])
        return cast(dict, cast(dict, latest)["sources"][0])

    def assert_suppressed(self, source: dict, *entity_keys: str) -> None:
        """Assert that the entities, and only those entities, are temporarily suppressed."""
        expected_end_date = str((datetime.now(tz=tzlocal()) + timedelta(days=7)).date())
        expected_entity_user_data = {
            key: {
                "status": "temporarily_suppressed",
                "status_end_date": expected_end_date,
                "excluded": True,
                "exclusion_end_date": expected_end_date,
            }
            for key in entity_keys
        }
        self.assertEqual(expected_entity_user_data, source.get("entity_user_data", {}))

    def test_suppress_new_entity(self):
        """Test that a new entity is temporarily suppressed and not counted."""
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"), self.measurement_data(start="2023-07-20", entity_keys=("1", "2"))
        )
        self.assert_suppressed(source, "2")
        latest = self.database.measurements.find_one(filter={"metric_uuid": METRIC_ID}, sort=[("start", -1)])
        self.assertEqual("1", cast(dict, latest)["count"]["value"])

    def test_do_not_suppress_when_parameter_is_zero(self):
        """Test that new entities are not suppressed if the number of days is zero."""
        self.source["parameters"]["temporary_suppression"] = "0"
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"), self.measurement_data(start="2023-07-20", entity_keys=("1", "2"))
        )
        self.assert_suppressed(source)

    def test_do_not_suppress_when_parameter_is_missing(self):
        """Test that new entities are not suppressed if the source has no temporary suppression parameter."""
        del self.source["parameters"]["temporary_suppression"]
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"), self.measurement_data(start="2023-07-20", entity_keys=("1", "2"))
        )
        self.assert_suppressed(source)

    def test_do_not_suppress_on_first_measurement(self):
        """Test that the entities of the first measurement are not suppressed."""
        source = self.create_measurements(self.measurement_data(entity_keys=("1", "2")))
        self.assert_suppressed(source)

    def test_do_not_suppress_on_first_measurement_of_copied_metric(self):
        """Test that the entities of the first measurement of a copied metric are not suppressed."""
        self.report["subjects"][SUBJECT_ID]["metrics"][METRIC_ID2] = {
            "type": "dependencies",
            "copied_from": METRIC_ID,
            "sources": {
                SOURCE_ID2: {"type": "pip", "copied_from": SOURCE_ID, "parameters": {"temporary_suppression": "7"}}
            },
        }
        self.create_measurements(self.measurement_data(start="2023-07-19"))
        create_measurement(
            self.database,
            self.measurement_data(
                start="2023-07-20", metric_uuid=METRIC_ID2, source_uuid=SOURCE_ID2, entity_keys=("1", "2")
            ),
        )
        inserted_measurement = self.database.measurements.find_one(filter={"metric_uuid": METRIC_ID2})
        self.assert_suppressed(cast(dict, inserted_measurement)["sources"][0])

    def test_do_not_suppress_when_source_parameters_changed(self):
        """Test that new entities are not suppressed if the source parameters changed since the latest measurement."""
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"),
            self.measurement_data(start="2023-07-20", entity_keys=("1", "2"), source_parameter_hash="new hash"),
        )
        self.assert_suppressed(source)

    def test_do_not_suppress_when_latest_measurement_has_no_hash(self):
        """Test that new entities are not suppressed if the latest measurement has no source parameter hash."""
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19", source_parameter_hash=""),
            self.measurement_data(start="2023-07-20", entity_keys=("1", "2")),
        )
        self.assert_suppressed(source)

    def test_do_not_suppress_when_new_measurement_has_no_hash(self):
        """Test that new entities are not suppressed if the new measurement has no source parameter hash."""
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"),
            self.measurement_data(start="2023-07-20", entity_keys=("1", "2"), source_parameter_hash=""),
        )
        self.assert_suppressed(source)

    def test_do_not_suppress_after_measurement_errors(self):
        """Test that new entities are not suppressed if the latest measurement has errors.

        The source parameters may have changed between the latest successful measurement and the measurement with
        errors, but only the latest measurement has a source parameter hash, so there's no way to tell.
        """
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"),
            self.measurement_data(start="2023-07-20", connection_error="Oops"),
            self.measurement_data(start="2023-07-21", connection_error="Oops"),
            self.measurement_data(start="2023-07-22", entity_keys=("1", "2")),
        )
        self.assert_suppressed(source)

    def test_do_not_suppress_when_source_parameters_changed_before_measurement_errors(self):
        """Test that new entities are not suppressed if the source parameters changed before a measurement error."""
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"),
            self.measurement_data(start="2023-07-20", connection_error="Oops", source_parameter_hash="new hash"),
            self.measurement_data(start="2023-07-21", entity_keys=("1", "2"), source_parameter_hash="new hash"),
        )
        self.assert_suppressed(source)

    def test_suppress_again_after_recovering_from_measurement_errors(self):
        """Test that new entities are suppressed again once the latest measurement is successful again."""
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"),
            self.measurement_data(start="2023-07-20", connection_error="Oops"),
            self.measurement_data(start="2023-07-21", entity_keys=("1", "2")),
            self.measurement_data(start="2023-07-22", entity_keys=("1", "2", "3")),
        )
        self.assert_suppressed(source, "3")

    def test_do_not_suppress_after_measurement_errors_when_source_parameters_changed(self):
        """Test that new entities are not suppressed if the source parameters changed to fix the error."""
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"),
            self.measurement_data(start="2023-07-20", connection_error="Oops"),
            self.measurement_data(start="2023-07-21", entity_keys=("1", "2"), source_parameter_hash="new hash"),
        )
        self.assert_suppressed(source)

    def test_keep_suppression(self):
        """Test that the suppression of an entity is kept in later measurements."""
        source = self.create_measurements(
            self.measurement_data(start="2023-07-19"),
            self.measurement_data(start="2023-07-20", entity_keys=("1", "2")),
            self.measurement_data(start="2023-07-21", entity_keys=("1", "2", "3")),
        )
        self.assert_suppressed(source, "2", "3")

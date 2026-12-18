"""Test the measurements model."""

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, cast

from dateutil.tz import tzutc
from packaging.version import Version

from shared.model.measurement import FloatRatingScaleMeasurement, Measurement, VersionNumberScaleMeasurement
from shared.model.metric import Metric
from shared.model.source import Source

from shared_test_code.base import DataModelTestCase
from shared_test_code.fixtures import METRIC_ID, SOURCE_ID, SOURCE_ID2

if TYPE_CHECKING:
    from shared.utils.type import SourceId


class MeasurementTestCase(DataModelTestCase):
    """Base class for measurement unit tests."""

    def metric(
        self,
        metric_type: str = "tests",
        sources: dict[SourceId, Source] | None = None,
        **kwargs,
    ) -> Metric:
        """Create a metric fixture."""
        metric_data = dict(
            type=metric_type,
            sources={
                SOURCE_ID: {"type": "azure_devops"},
                SOURCE_ID2: {"type": "azure_devops"},
            }
            if sources is None
            else sources,
            **kwargs,
        )
        return Metric(self.DATA_MODEL, metric_data, METRIC_ID)

    @staticmethod
    def measurement(metric: Metric, **kwargs) -> Measurement:
        """Create a measurement fixture."""
        measurement = Measurement(metric, **kwargs)
        measurement.update_measurement()
        return measurement


class CountScaleMeasurementTest(MeasurementTestCase):
    """Tests for the measurement count scale."""

    def test_default_value(self):
        """Test the default value."""
        measurement = Measurement(self.metric())
        count_scale = measurement.scale_measurement("count")
        count_scale.update_value_and_status()
        self.assertEqual("0", count_scale._calculate_value())  # noqa: SLF001

    def test_default_status(self):
        """Test the default status."""
        measurement = Measurement(self.metric())
        count_scale = measurement.scale_measurement("count")
        count_scale.update_value_and_status()
        self.assertIsNone(count_scale.status())

    def test_default_status_start(self):
        """Test the default status start."""
        measurement = Measurement(self.metric())
        count_scale = measurement.scale_measurement("count")
        self.assertIsNone(count_scale.status_start())

    def test_updated_status_start(self):
        """Test the default status start."""
        measurement = Measurement(self.metric())
        count_scale = measurement.scale_measurement("count")
        count_scale.update_value_and_status()
        self.assertIsNotNone(count_scale.status_start())

    def test_accepted_debt_without_value(self):
        """Test the accepted debt status without value."""
        measurement = Measurement(self.metric(accept_debt=True))
        count_scale = measurement.scale_measurement("count")
        count_scale.update_value_and_status()
        self.assertIsNone(count_scale["value"])
        self.assertEqual("debt_target_met", count_scale.status())

    def test_near_target_met(self):
        """Test the near target met status."""
        metric = self.metric(
            target="10",
            near_target="5",
            sources={SOURCE_ID: cast("Source", {"type": "azure_devops"})},
        )
        measurement = Measurement(
            metric,
            sources=[{"source_uuid": SOURCE_ID, "value": "7", "parse_error": "", "connection_error": ""}],
        )
        count_scale = measurement["count"]
        count_scale.update_targets()
        count_scale.update_value_and_status()
        self.assertEqual("near_target_met", count_scale.status())

    def test_accepted_debt_with_value(self):
        """Test the accepted debt status with value."""
        metric = self.metric(
            accept_debt=True,
            direction="<",
            debt_target="5",
            sources={SOURCE_ID: cast("Source", {"type": "azure_devops"})},
        )
        measurement = Measurement(
            metric,
            sources=[{"source_uuid": SOURCE_ID, "value": "3", "parse_error": "", "connection_error": ""}],
        )
        count_scale = measurement["count"]
        count_scale.update_targets()
        count_scale.update_value_and_status()
        self.assertEqual("3", count_scale["value"])
        self.assertEqual("3", measurement.value())
        self.assertEqual("debt_target_met", count_scale.status())


class FloatRatingScaleMeasurementTest(MeasurementTestCase):
    """Tests for the float rating scale."""

    def rating_measurement(self, *values: str) -> FloatRatingScaleMeasurement:
        """Create a rating scale measurement fixture with one source per value."""
        sources = {
            SOURCE_ID: cast("Source", {"type": "sigrid"}),
            SOURCE_ID2: cast("Source", {"type": "sigrid"}),
        }
        metric = self.metric(metric_type="duplication_rating", sources=sources)
        measurement = Measurement(metric, sources=[{"source_uuid": SOURCE_ID, "value": value} for value in values])
        return cast(FloatRatingScaleMeasurement, measurement.scale_measurement("float_rating"))

    def test_calculate_value(self):
        """Test that the rating is parsed as a decimal number, unlike the values of the count scale."""
        self.assertEqual("4.6", self.rating_measurement("4.6")._calculate_value())  # noqa: SLF001

    def test_calculate_value_with_multiple_sources(self):
        """Test that the worst rating is reported when the metric has multiple sources."""
        self.assertEqual("3.4", self.rating_measurement("4.6", "3.4")._calculate_value())  # noqa: SLF001

    def test_better_or_equal_when_more_is_better(self):
        """Test that ratings are compared as decimal numbers, so that 4.9 is better than 4.61."""
        rating = self.rating_measurement("4.9")
        rating["direction"] = ">"
        self.assertTrue(rating._better_or_equal("4.9", "4.61"))  # noqa: SLF001
        self.assertFalse(rating._better_or_equal("4.61", "4.9"))  # noqa: SLF001

    def test_better_or_equal_when_fewer_is_better(self):
        """Test value comparison when fewer is better."""
        rating = self.rating_measurement("1.5")
        rating["direction"] = "<"
        self.assertTrue(rating._better_or_equal("1.5", "2.5"))  # noqa: SLF001

    def test_better_or_equal_without_values(self):
        """Test that missing values are treated as zero."""
        rating = self.rating_measurement("1.5")
        rating["direction"] = ">"
        self.assertTrue(rating._better_or_equal(None, None))  # noqa: SLF001

    def rating_status(self, value: str) -> Measurement:
        """Create a measurement fixture for a metric with the float rating scale."""
        metric = self.metric(
            metric_type="duplication_rating",
            sources={SOURCE_ID: cast("Source", {"type": "sigrid"})},
            target="4",
            near_target="3",
        )
        source = {"source_uuid": SOURCE_ID, "value": value, "parse_error": None, "connection_error": None}
        return self.measurement(metric, sources=[source])

    def test_status_target_met(self):
        """Test that a rating better than the target meets the target."""
        measurement = self.rating_status("4.6")
        self.assertEqual("4.6", measurement["float_rating"]["value"])
        self.assertEqual("target_met", measurement["float_rating"]["status"])

    def test_status_near_target_met(self):
        """Test that a rating between the near target and the target almost meets the target."""
        self.assertEqual("near_target_met", self.rating_status("3.5")["float_rating"]["status"])

    def test_status_target_not_met(self):
        """Test that a rating below the near target does not meet the target."""
        self.assertEqual("target_not_met", self.rating_status("2.5")["float_rating"]["status"])


class VersionNumberScaleMeasurementTest(MeasurementTestCase):
    """Tests for the version number scale."""

    def test_calculate_value(self):
        """Test calculate value."""
        measurement = Measurement(self.metric())
        vn_s_m = VersionNumberScaleMeasurement(previous_scale_measurement=None, measurement=measurement)
        value = vn_s_m._calculate_value()  # noqa: SLF001
        self.assertEqual(value, "0")

    def test_better_or_equal(self):
        """Test value comparison."""
        measurement = Measurement(self.metric())
        vn_s_m = VersionNumberScaleMeasurement(previous_scale_measurement=None, measurement=measurement, direction="<")
        better_or_equal = vn_s_m._better_or_equal("0", "1")  # noqa: SLF001
        self.assertTrue(better_or_equal)

    def test_parse_version(self):
        """Parse a None version."""
        version = VersionNumberScaleMeasurement.parse_version(None)
        self.assertEqual(Version("0"), version)

    def test_parse_invalid_version(self):
        """Parse an invalid version."""
        version = VersionNumberScaleMeasurement.parse_version("This is not a version number")
        self.assertEqual(Version("0"), version)


class MeasurementTest(MeasurementTestCase):
    """Unit tests for the measurement class."""

    def test_copy(self):
        """Test that the copy has new timestamps."""
        timestamp = "2020-01-01"
        measurement_copy = Measurement(self.metric(), start=timestamp, end=timestamp).copy()
        self.assertNotIn(timestamp, measurement_copy["start"], measurement_copy["end"])

    def test_equals(self):
        """Test that equal measurements compare equal."""
        measurement_1 = Measurement(self.metric())
        measurement_2 = Measurement(self.metric())
        self.assertTrue(measurement_1.equals(measurement_2))

    def test_equals_with_different_scales(self):
        """Test that measurements with different status are not equal."""
        measurement_1 = Measurement(self.metric(), {"count": {"status": "target_met"}})
        measurement_2 = Measurement(self.metric(), {"count": {"status": "target_not_met"}})
        self.assertFalse(measurement_1.equals(measurement_2))

    def test_equals_with_different_sources(self):
        """Test that measurements with different sources are not equal."""
        measurement_1 = Measurement(self.metric(), sources=[{"source_uuid": SOURCE_ID}])
        measurement_2 = Measurement(self.metric())
        self.assertFalse(measurement_1.equals(measurement_2))

    def test_equals_with_different_issue_statuses(self):
        """Test that measurements with different issue statuses are not equal."""
        measurement_1 = Measurement(self.metric(), issue_status=[{"issue_id": "issue_id"}])
        measurement_2 = Measurement(self.metric())
        self.assertFalse(measurement_1.equals(measurement_2))

    def test_entity_user_data(self):
        """Copy the user data."""
        measurement_1 = Measurement(
            self.metric(),
            sources=[
                {"source_uuid": SOURCE_ID, "type": "azure_devops", "entity_user_data": {"key": {}}},
            ],
        )
        measurement_2 = Measurement(
            self.metric(),
            sources=[
                {"source_uuid": SOURCE_ID, "type": "azure_devops"},
                {"source_uuid": SOURCE_ID2, "type": "azure_devops"},
            ],
        )

        measurement_2.copy_entity_user_data(measurement_1)
        for source in measurement_2.sources():
            if source["source_uuid"] == SOURCE_ID:
                self.assertIn("entity_user_data", source)

    def test_suppress_new_entities(self):
        """Test that new entities are temporarily suppressed and not counted."""
        source = {"type": "azure_devops", "parameters": {"temporary_suppression": "7"}}
        metric = self.metric(metric_type="issues", sources={SOURCE_ID: cast(Source, source)})
        measurement_1 = Measurement(
            metric, sources=[{"source_uuid": SOURCE_ID, "type": "azure_devops", "entities": [{"key": "old"}]}]
        )
        measurement_2 = Measurement(
            metric,
            sources=[
                {
                    "source_uuid": SOURCE_ID,
                    "type": "azure_devops",
                    "value": "2",
                    "entities": [{"key": "old"}, {"key": "new"}],
                    "parse_error": None,
                    "connection_error": None,
                },
            ],
        )
        measurement_2.suppress_new_entities(measurement_1)
        measurement_2.update_measurement()
        self.assertEqual(["new"], list(measurement_2.sources()[0]["entity_user_data"].keys()))
        self.assertEqual("1", measurement_2.value())

    def test_entity_user_data_from_copied_source(self):
        """Copy the user data from a copied source."""
        measurement_1 = Measurement(
            self.metric(),
            sources=[
                {
                    "source_uuid": SOURCE_ID,
                    "type": "azure_devops",
                    "entity_user_data": {"key": {}},
                },
            ],
        )
        measurement_2 = Measurement(
            self.metric(sources={SOURCE_ID2: cast(Source, {"copied_from": SOURCE_ID})}),
            sources=[{"source_uuid": SOURCE_ID2, "type": "azure_devops"}],
        )

        measurement_2.copy_entity_user_data(measurement_1)
        self.assertIn("key", measurement_2.sources()[0]["entity_user_data"])

    def test_entity_user_data_with_copied_source_alongside_original(self):
        """Test that a copied source's own user data is preserved when both the original and the copy coexist."""
        metric = self.metric(
            sources={SOURCE_ID: cast(Source, {}), SOURCE_ID2: cast(Source, {"copied_from": SOURCE_ID})},
        )
        measurement_1 = Measurement(
            metric,
            sources=[
                {
                    "source_uuid": SOURCE_ID,
                    "type": "azure_devops",
                    "entities": [{"key": "original_key"}],
                    "entity_user_data": {"original_key": {"status": "false_positive"}},
                },
                {
                    "source_uuid": SOURCE_ID2,
                    "type": "azure_devops",
                    "entities": [{"key": "copy_key"}],
                    "entity_user_data": {"copy_key": {"status": "wont_fix"}},
                },
            ],
        )
        measurement_2 = Measurement(
            metric,
            sources=[
                {"source_uuid": SOURCE_ID, "type": "azure_devops", "entities": [{"key": "original_key"}]},
                {"source_uuid": SOURCE_ID2, "type": "azure_devops", "entities": [{"key": "copy_key"}]},
            ],
        )
        measurement_2.copy_entity_user_data(measurement_1)
        original_source = measurement_2.sources()[0]
        copy_source = measurement_2.sources()[1]
        self.assertEqual("false_positive", original_source["entity_user_data"]["original_key"]["status"])
        self.assertEqual("wont_fix", copy_source["entity_user_data"]["copy_key"]["status"])

    def test_copy_first_seen_timestamps(self):
        """Test that the first seen timestamps can be copied."""
        measurement_1 = Measurement(
            self.metric(),
            sources=[
                {
                    "source_uuid": SOURCE_ID,
                    "type": "azure_devops",
                    "entities": [{"key": "key1", "first_seen": "2023-07-15"}],
                },
            ],
        )
        measurement_2 = Measurement(
            self.metric(),
            sources=[
                {
                    "source_uuid": SOURCE_ID,
                    "type": "azure_devops",
                    "entities": [{"key": "key1", "first_seen": "2023-07-16"}],
                },
                {
                    "source_uuid": SOURCE_ID2,
                    "type": "azure_devops",
                    "entities": [{"key": "key1", "first_seen": "2023-07-17"}],
                },
            ],
        )
        measurement_2.copy_entity_first_seen_timestamps(measurement_1)
        self.assertEqual("2023-07-15", measurement_2["sources"][0]["entities"][0]["first_seen"])
        self.assertEqual("2023-07-17", measurement_2["sources"][1]["entities"][0]["first_seen"])

    def test_copy_first_seen_timestamps_from_copied_source(self):
        """Test that the first seen timestamps can be copied from a copied source."""
        measurement_1 = Measurement(
            self.metric(),
            sources=[
                {
                    "source_uuid": SOURCE_ID,
                    "type": "azure_devops",
                    "entities": [{"key": "key1", "first_seen": "2023-07-15"}],
                },
            ],
        )
        measurement_2 = Measurement(
            self.metric(sources={SOURCE_ID2: cast(Source, {"copied_from": SOURCE_ID})}),
            sources=[
                {
                    "source_uuid": SOURCE_ID2,
                    "type": "azure_devops",
                    "entities": [{"key": "key1", "first_seen": "2023-07-17"}],
                },
            ],
        )
        measurement_2.copy_entity_first_seen_timestamps(measurement_1)
        self.assertEqual("2023-07-15", measurement_2["sources"][0]["entities"][0]["first_seen"])

    def test_status_missing(self):
        """Test the measurement status is missing if the measurement has no sources."""
        measurement = Measurement(self.metric())
        self.assertEqual(None, measurement.status())

    def test_status_target_met(self):
        """Test the measurement status is target met if the measurement has sources with the right measurements."""
        measurement = self.measurement(
            self.metric(),
            sources=[
                {"source_uuid": SOURCE_ID, "value": "0", "total": "100", "parse_error": None, "connection_error": None},
                {
                    "source_uuid": SOURCE_ID2,
                    "value": "0",
                    "total": "100",
                    "parse_error": None,
                    "connection_error": None,
                },
            ],
        )
        self.assertEqual("target_met", measurement.status())

    def test_status_informative(self):
        """Test the measurement status is informative if the metric has target evaluation turned off."""
        measurement = self.measurement(
            self.metric(evaluate_targets=False),
            sources=[
                {"source_uuid": SOURCE_ID, "value": "5", "total": "100", "parse_error": None, "connection_error": None},
                {
                    "source_uuid": SOURCE_ID2,
                    "value": "7",
                    "total": "100",
                    "parse_error": None,
                    "connection_error": None,
                },
            ],
        )
        self.assertEqual("informative", measurement.status())

    def test_status_debt_target_with_failing_source(self):
        """Test the measurement status is debt target met if the metric has failing sources and tech debt accepted."""
        measurement = self.measurement(
            self.metric(accept_debt=True, debt_target="100"),
            sources=[
                {
                    "source_uuid": SOURCE_ID,
                    "value": None,
                    "total": None,
                    "parse_error": "Failed!",
                    "connection_error": None,
                },
            ],
        )
        self.assertEqual("debt_target_met", measurement.status())

    def test_debt_target_expired(self):
        """Test that the debt target is considered to be expired when all issues have been done."""
        measurement = self.measurement(
            self.metric(accept_debt=True, debt_target="100", issue_ids=["FOO-40"]),
            count={"debt_target": "100"},
            issue_status=[{"status_category": "done", "issue_id": "FOO-40"}],
        )
        self.assertTrue(measurement.debt_target_expired())

    def test_debt_target_not_expired(self):
        """Test that the debt target is not considered to be expired without issues."""
        measurement = self.measurement(
            self.metric(accept_debt=True, debt_target="100"),
            count={"debt_target": "100"},
            issue_status=[],
        )
        self.assertFalse(measurement.debt_target_expired())

    def test_debt_target_not_expired_when_new_issue_added(self):
        """Test that debt target is not expired when a new issue is added."""
        measurement = self.measurement(
            self.metric(accept_debt=True, debt_target="100", issue_ids=["FOO-41", "FOO-42"]),
            count={"debt_target": "100"},
            issue_status=[{"status_category": "done", "issue_id": "FOO-41"}],
        )
        self.assertFalse(measurement.debt_target_expired())

    def test_accept_missing_sources_as_tech_debt(self):
        """Test that the fact that no sources have been configured can be accepted as technical debt."""
        metric = Metric(self.DATA_MODEL, {"type": "tests", "accept_debt": True}, METRIC_ID)
        measurement = self.measurement(metric)
        self.assertEqual("debt_target_met", measurement.status())

    def test_accept_missing_sources_as_tech_debt_expired(self):
        """Test that having no sources accepted as technical debt can also expire."""
        metric = Metric(
            self.DATA_MODEL,
            {"type": "tests", "accept_debt": True, "debt_end_date": "2020-01-01"},
            METRIC_ID,
        )
        measurement = self.measurement(metric)
        self.assertIsNone(measurement.status())

    def test_sources_ok(self):
        """Test that the measurement sources are ok if they support the metric and don't have errors."""
        measurement = self.measurement(
            self.metric(),
            sources=[
                {"source_uuid": SOURCE_ID, "value": "5", "total": "100", "parse_error": None, "connection_error": None},
                {
                    "source_uuid": SOURCE_ID2,
                    "value": "7",
                    "total": "100",
                    "parse_error": None,
                    "connection_error": None,
                },
            ],
        )
        self.assertTrue(measurement.sources_ok())

    def test_sources_not_ok_on_parse_error(self):
        """Test that the measurement sources are not ok if they have errors."""
        measurement = self.measurement(
            self.metric(),
            sources=[
                {
                    "source_uuid": SOURCE_ID,
                    "value": None,
                    "total": None,
                    "parse_error": "Oops!",
                    "connection_error": None,
                },
                {
                    "source_uuid": SOURCE_ID2,
                    "value": "7",
                    "total": "100",
                    "parse_error": None,
                    "connection_error": None,
                },
            ],
        )
        self.assertFalse(measurement.sources_ok())

    def test_sources_not_ok_on_connection_error(self):
        """Test that the measurement sources are not ok if they have errors."""
        measurement = self.measurement(
            self.metric(),
            sources=[
                {
                    "source_uuid": SOURCE_ID,
                    "value": None,
                    "total": None,
                    "parse_error": None,
                    "connection_error": "Oops!",
                },
                {
                    "source_uuid": SOURCE_ID2,
                    "value": "7",
                    "total": "100",
                    "parse_error": None,
                    "connection_error": None,
                },
            ],
        )
        self.assertFalse(measurement.sources_ok())

    def test_sources_not_ok_on_config_error(self):
        """Test that the measurement sources are not ok if they have errors."""
        measurement = self.measurement(
            self.metric(metric_type="sentiment"),
            sources=[
                {"source_uuid": SOURCE_ID, "value": "5", "total": "100", "parse_error": None, "connection_error": None},
                {
                    "source_uuid": SOURCE_ID2,
                    "value": "7",
                    "total": "100",
                    "parse_error": None,
                    "connection_error": None,
                },
            ],
        )
        self.assertFalse(measurement.sources_ok())


class SummarizeMeasurementTest(MeasurementTestCase):
    """Unit tests for the measurement summary."""

    def test_summarize(self):
        """Test the measurement summary."""
        measurement = self.measurement(self.metric())
        self.assertEqual(
            {
                "count": {"value": None, "status": None},
                "start": measurement["start"],
                "end": measurement["end"],
            },
            measurement.summarize(),
        )

    def test_summarize_with_non_default_start_date(self):
        """Test the measurement summary when the measurement has a specific start date."""
        timestamp = (datetime.now(tz=tzutc()) - timedelta(days=1)).isoformat()
        measurement = self.measurement(self.metric(), start=timestamp, end=timestamp)
        self.assertEqual(
            {"count": {"value": None, "status": None}, "start": timestamp, "end": timestamp},
            measurement.summarize(),
        )


class CalculateMeasurementValueTest(MeasurementTestCase):
    """Unit tests for calculating the measurement value from one or more source measurements."""

    def setUp(self):
        """Extend to reset the source counter."""
        super().setUp()
        self.source_count = 0

    def source(
        self,
        metric: Metric,
        parse_error: str | None = None,
        total: str | None = None,
        value: str | None = None,
    ) -> Source:
        """Create a source fixture."""
        self.source_count += 1
        source_id = SOURCE_ID if self.source_count == 1 else SOURCE_ID2
        return Source(
            source_id,
            metric,
            {
                "source_uuid": source_id,
                "connection_error": None,
                "parse_error": parse_error,
                "total": total,
                "value": value,
            },
        )

    def test_no_source_measurements(self):
        """Test that the measurement value is None if there are no sources."""
        measurement = self.measurement(self.metric())
        self.assertEqual(None, measurement["count"]["value"])

    def test_error(self):
        """Test that the measurement value is None if a source has an error."""
        metric = self.metric()
        measurement = self.measurement(metric, sources=[self.source(metric, parse_error="error")])
        self.assertEqual(None, measurement["count"]["value"])

    def test_add_two_sources(self):
        """Test that the values of two sources are added."""
        metric = self.metric()
        measurement = self.measurement(
            metric,
            sources=[self.source(metric, value="10"), self.source(metric, value="20")],
        )
        self.assertEqual("30", measurement["count"]["value"])

    def test_max_two_sources(self):
        """Test that the max value of two sources is returned."""
        metric = self.metric(metric_type="source_up_to_dateness")
        measurement = self.measurement(
            metric,
            sources=[self.source(metric, value="10"), self.source(metric, value="20")],
        )
        self.assertEqual("20", measurement["count"]["value"])

    def test_max_two_sources_uses_min_when_direction_is_reversed(self):
        """Test that the max value of two sources is returned."""
        metric = self.metric(metric_type="source_up_to_dateness", direction=">")
        measurement = self.measurement(
            metric,
            sources=[self.source(metric, value="10"), self.source(metric, value="20")],
        )
        self.assertEqual("10", measurement["count"]["value"])

    def test_ignored_entities(self):
        """Test that the number of ignored entities is subtracted."""
        metric = self.metric(sources={SOURCE_ID: cast("Source", {"type": "junit"})})
        source = self.source(metric, value="10")
        source["entities"] = [
            {"key": "entity1"},
            {"key": "entity2"},
            {"key": "entity3"},
            {"key": "entity4"},
        ]
        source["entity_user_data"] = {
            "entity1": {"status": "fixed"},
            "entity2": {"status": "wont_fix", "status_end_date": "3000-01-01T00:00:00+00:00"},
            "entity3": {"status": "false_positive", "status_end_date": "2022-02-05T00:00:00+00:00"},
        }
        measurement = self.measurement(metric, sources=[source])
        self.assertEqual("8", measurement["count"]["value"])

    def test_value_ignored_entities(self):
        """Test that the summed value of ignored entities is subtracted, if an entity attribute should be used."""
        metric = self.metric()
        source = self.source(metric, value="10")
        source["entities"] = [
            {"key": "entity1", "counted_tests": 3},
            {"key": "entity2", "counted_tests": 5},
            {"key": "entity3", "counted_tests": 2},
            {"key": "entity4", "counted_tests": 10},
        ]
        source["entity_user_data"] = {
            "entity1": {"status": "fixed"},
            "entity2": {"status": "wont_fix"},
            "entity3": {"status": "false_positive"},
        }
        measurement = self.measurement(metric, sources=[source])
        self.assertEqual("0", measurement["count"]["value"])

    def test_percentages_with_sum(self):
        """Test that the percentages of multiple sources are added."""
        metric = self.metric()
        sources = [
            self.source(metric, value="10", total="70"),
            self.source(metric, value="20", total="50"),
        ]
        measurement = self.measurement(metric, sources=sources)
        self.assertEqual(str(round(100 * (10.0 + 20.0) / (70.0 + 50.0))), measurement["percentage"]["value"])

    def test_percentages_with_min(self):
        """Test that the minimum of the percentages of multiple sources is taken.

        Note that there are no metrics in the data model that support the percentage scale and use the maximum to
        add multiple sources, so there is no test_percentages_with_max().
        """
        metric = self.metric(
            metric_type="performancetest_stability",
            sources={
                SOURCE_ID: cast("Source", {"type": "performancetest_runner"}),
                SOURCE_ID2: cast("Source", {"type": "performancetest_runner"}),
            },
        )
        sources = [
            self.source(metric, value="10", total="70"),
            self.source(metric, value="20", total="50"),
        ]
        measurement = self.measurement(metric, sources=sources)
        self.assertEqual(str(round(100 * (10.0 / 70.0))), measurement["percentage"]["value"])

    def test_percentages_with_min_use_max_when_direction_is_reversed(self):
        """Test that the maximum of the percentages of multiple sources is taken if the direction is reversed."""
        metric = self.metric(
            direction="<",
            metric_type="performancetest_stability",
            sources={
                SOURCE_ID: cast("Source", {"type": "performancetest_runner"}),
                SOURCE_ID2: cast("Source", {"type": "performancetest_runner"}),
            },
        )
        sources = [
            self.source(metric, value="10", total="70"),
            self.source(metric, value="20", total="50"),
        ]
        measurement = self.measurement(metric, sources=sources)
        self.assertEqual(str(round(100 * (20.0 / 50.0))), measurement["percentage"]["value"])

    def test_percentages_with_min_use_max_when_direction_is_set_but_not_reversed(self):
        """Test that the minimum of the percentages is taken if the direction is set but not reversed."""
        metric = self.metric(
            direction=">",
            metric_type="performancetest_stability",
            sources={
                SOURCE_ID: cast("Source", {"type": "performancetest_runner"}),
                SOURCE_ID2: cast("Source", {"type": "performancetest_runner"}),
            },
        )
        sources = [
            self.source(metric, value="10", total="70"),
            self.source(metric, value="20", total="50"),
        ]
        measurement = self.measurement(metric, sources=sources)
        self.assertEqual(str(round(100 * (10.0 / 70.0))), measurement["percentage"]["value"])

    def test_percentage_is_zero(self):
        """Test that the percentage is zero when the total is zero and the direction is 'fewer is better'."""
        metric = self.metric(direction="<")
        sources = [self.source(metric, value="0", total="0")]
        measurement = self.measurement(metric, sources=sources)
        self.assertEqual("0", measurement["percentage"]["value"])

    def test_percentage_is_100(self):
        """Test that the percentage is 100 when the total is zero and the direction is 'more is better'."""
        metric = self.metric(direction=">")
        sources = [self.source(metric, value="0", total="0")]
        measurement = self.measurement(metric, sources=sources)
        self.assertEqual("100", measurement["percentage"]["value"])

    def test_multiple_percentages_with_zero_denominator(self):
        """Test that the value is the calculated percentage when the scale is percentage."""
        metric = self.metric(scale="percentage", direction="<")
        sources = [
            self.source(metric, value="10", total="70"),
            self.source(metric, value="0", total="0"),
        ]
        measurement = self.measurement(metric, sources=sources)
        self.assertEqual(str(round(100 * 10.0 / 70.0)), measurement["percentage"]["value"])

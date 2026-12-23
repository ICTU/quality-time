"""Base class for source collector unit tests."""

import io
import logging
import unittest
import zipfile
from typing import TYPE_CHECKING, cast
from unittest.mock import DEFAULT as STOP_SENTINEL
from unittest.mock import AsyncMock, Mock, PropertyMock, patch

import aiohttp

from shared.model.metric import Metric

from base_collectors import MetricCollector
from model import MetricMeasurement

from shared_test_code.fixtures import METRIC_ID

if TYPE_CHECKING:
    from collections.abc import Mapping


class SourceCollectorTestCase(unittest.IsolatedAsyncioTestCase):
    """Base class for source collector unit tests."""

    METRIC_TYPE = SOURCE_TYPE = "Subclass responsibility"

    @classmethod
    def setUpClass(cls) -> None:
        """Override to disable logging and load the data model so it is available for all unit tests."""
        logging.disable(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls) -> None:
        """Override to reset logging."""
        logging.disable(logging.NOTSET)

    def setUp(self) -> None:
        """Extend to set up the source and metric under test."""
        self.sources: dict = {
            "source_id": {"type": self.SOURCE_TYPE, "parameters": {"url": f"https://{self.SOURCE_TYPE}"}}
        }
        self.metric = Metric({}, {"type": self.METRIC_TYPE, "sources": self.sources}, METRIC_ID)

    async def collect(  # noqa: PLR0913
        self,
        *,
        get_request_json_return_value: Mapping | list | None = None,
        get_request_json_side_effect=None,
        get_request_side_effect=None,
        get_request_content: bytes = b"",
        get_request_text: str = "",
        get_request_headers=None,
        get_request_links: dict[str, dict[str, str]] | None = None,
        post_request_side_effect=None,
        post_request_json_return_value: dict | None = None,
        post_request_json_side_effect=None,
        return_mocks: bool = False,
    ) -> MetricMeasurement | tuple[MetricMeasurement | None, Mock, Mock] | None:
        """Collect the metric."""
        get_response = self.__get_response(
            get_request_json_return_value,
            get_request_json_side_effect,
            get_request_content,
            get_request_text,
            get_request_headers,
            get_request_links,
        )
        post_response = self.__post_response(post_request_json_return_value, post_request_json_side_effect)
        get = AsyncMock(return_value=get_response, side_effect=get_request_side_effect)
        post = AsyncMock(return_value=post_response, side_effect=post_request_side_effect)
        with patch("aiohttp.ClientSession.get", get), patch("aiohttp.ClientSession.post", post):
            async with aiohttp.ClientSession() as session:
                result = await MetricCollector(session, self.metric).collect()
                return (result, get, post) if return_mocks else result

    async def collect_measurement(self, *args, **kwargs) -> MetricMeasurement:
        """Collect a measurement."""
        return cast(MetricMeasurement, await self.collect(*args, **kwargs))

    async def collect_measurement_and_mocks(self, *args, **kwargs) -> tuple[MetricMeasurement, Mock, Mock]:
        """Collect a measurement and return the mocks as well."""
        return cast(tuple[MetricMeasurement, Mock, Mock], await self.collect(*args, **kwargs, return_mocks=True))

    @staticmethod
    def __get_response(  # noqa: PLR0913, PLR0917
        json_return_value: Mapping | list | None,
        json_side_effect,
        content: bytes,
        text: str,
        headers,
        links: dict[str, dict[str, str]] | None,
    ) -> AsyncMock:
        """Create the mock get response."""
        get_response = AsyncMock()
        get_response.json = AsyncMock(return_value=json_return_value, side_effect=json_side_effect)
        get_response.read.return_value = content
        get_response.text.return_value = text
        type(get_response).headers = PropertyMock(return_value=headers or {})
        type(get_response).links = PropertyMock(return_value={}, side_effect=[links, {}] if links else None)
        type(get_response).filename = PropertyMock(return_value="")
        return get_response

    @staticmethod
    def __post_response(json_return_value, json_side_effect: list | None = None) -> AsyncMock:
        """Create the mock post response."""
        post_response = AsyncMock()
        if json_side_effect:
            # Convenience: put the last side effect into return value, so we don't need to specify it separately.
            # This is particularly useful as AsyncMock apparently does not stop iterating upon StopAsyncIteration.
            # Therefore STOP_SENTINEL is passed, which makes the mock default to return value instead of side effects.
            if not json_return_value:
                json_return_value = json_side_effect[-1]
            json_side_effect.append(STOP_SENTINEL)
        post_response.json = AsyncMock(return_value=json_return_value, side_effect=json_side_effect)
        return post_response

    def assert_measurement(
        self,
        measurement: MetricMeasurement,
        *,
        source_index: int = 0,
        **attributes: list | str | None,
    ) -> None:
        """Assert that the measurement has the expected attributes."""
        for attribute_key in ("connection_error", "parse_error"):
            error_message = getattr(measurement.sources[source_index], attribute_key)
            if (attribute_value := attributes.get(attribute_key)) is not None:
                attributes.update(value=None, total=None, entities=None)
                self.assertIn(attribute_value, error_message)
            else:
                # If the error message contains a traceback, make sure it's neatly printed:
                if error_message and error_message.startswith("Traceback"):  # pragma: no cover
                    error_message_to_check, error_message_to_print = error_message[:50] + "...", error_message
                else:
                    error_message_to_check, error_message_to_print = error_message, None
                self.assertIsNone(error_message_to_check, error_message_to_print)
        for attribute_key in ("value", "total", "entities", "api_url", "landing_url", "info_message"):
            if (attribute_value := attributes.get(attribute_key, "value not specified")) != "value not specified":
                self.__assert_measurement_source_attribute(attribute_key, attribute_value, measurement, source_index)

    def __assert_measurement_source_attribute(
        self,
        attribute_key: str,
        expected_attribute_value: list | str | None,
        measurement: MetricMeasurement,
        source_index: int,
    ) -> None:
        """Assert that the measurement source attribute has the expected value."""
        attribute_value = getattr(measurement.sources[source_index], attribute_key)
        if isinstance(expected_attribute_value, list):
            for expected_entity, actual_entity in zip(expected_attribute_value, attribute_value, strict=True):
                expected_entity["first_seen"] = actual_entity["first_seen"] = "ignore first seen timestamp"
                self.assertDictEqual(expected_entity, actual_entity)
            self.assertEqual(len(expected_attribute_value), len(attribute_value), attribute_key)
        else:
            self.assertEqual(expected_attribute_value, attribute_value, attribute_key)

    @staticmethod
    def zipped_report(*filenames_and_contents: tuple[str, str]) -> bytes:
        """Return a zipped report."""
        bytes_io = io.BytesIO()
        with zipfile.ZipFile(bytes_io, mode="w") as zipped_report:
            for filename, content in filenames_and_contents:
                zipped_report.writestr(filename, content)
        return bytes_io.getvalue()

    def set_source_parameter(self, key: str, value: str | list[str]) -> None:
        """Set a source parameter."""
        self.sources["source_id"]["parameters"][key] = value

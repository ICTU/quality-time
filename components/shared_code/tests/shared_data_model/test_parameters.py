"""Unit tests for the parameter model."""

from shared_data_model import DATA_MODEL
from shared_data_model.meta.parameter import DEFAULT_PARAMETER_LAYOUT
from shared_data_model.parameters import (
    IntegerParameter,
    MultipleChoiceWithoutDefaultsParameter,
    TemporarySuppression,
)

from .meta.base import MetaModelTestCase


class IntegerParameterTest(MetaModelTestCase):
    """Integer parameter unit tests."""

    def test_check_unit(self):
        """Test that a parameter with the integer type also has a unit."""
        model_kwargs = {"name": "Parameter", "type": "integer", "metrics": ["loc"]}
        expected_message = "Parameter Parameter has no unit"
        self.check_validation_error(expected_message, IntegerParameter, **model_kwargs)


class MultipleChoiceParameterTest(MetaModelTestCase):
    """Multiple choice parameter unit tests."""

    def test_check_default_value(self):
        """Test that a multiple choice parameter without default value reports an error if a default value is passed."""
        model_kwargs = {
            "name": "Parameter",
            "type": "multiple_choice_without_defaults",
            "metrics": ["loc"],
            "default_value": ["foo"],
        }
        expected_message = "Parameter Parameter has default value ['foo'], should be an empty list"
        self.check_validation_error(expected_message, MultipleChoiceWithoutDefaultsParameter, **model_kwargs)


class TemporarySuppressionParameterTest(MetaModelTestCase):
    """Temporary suppression parameter unit tests."""

    def test_sources_with_entities_have_temporary_suppression_parameter(self):
        """Test that each source with entities has the temporary suppression parameter, for its entity metrics."""
        for source_type, source in DATA_MODEL.sources.items():
            with self.subTest(source_type=source_type):
                if source.entities:
                    parameter = source.parameters["temporary_suppression"]
                    self.assertIsInstance(parameter, TemporarySuppression)
                    self.assertEqual(sorted(source.entities.keys()), sorted(parameter.metrics))
                    self.assertEqual("0", parameter.default_value)
                    self.assertIn("suppression", source.parameter_layout)
                else:
                    self.assertNotIn("temporary_suppression", source.parameters)

    def test_default_parameter_layout_groups_do_not_overlap(self):
        """Test that the parameter groups of the default parameter layout have no parameters in common."""
        parameters = [parameter for group in DEFAULT_PARAMETER_LAYOUT.values() for parameter in group.parameters]
        self.assertEqual(len(parameters), len(set(parameters)))

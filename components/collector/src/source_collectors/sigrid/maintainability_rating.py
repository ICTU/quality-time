"""Sigrid maintainability rating collector."""

from .base import SigridMaintainabilityRatingBase


class SigridMaintainabilityRating(SigridMaintainabilityRatingBase):
    """Collector to get the maintainability rating of a system from Sigrid."""

    RATING = "maintainability"
    RATING_NAME = "maintainability"

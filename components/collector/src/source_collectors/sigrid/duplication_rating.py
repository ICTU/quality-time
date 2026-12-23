"""Sigrid duplication rating collector."""

from .base import SigridMaintainabilityRatingBase


class SigridDuplicationRating(SigridMaintainabilityRatingBase):
    """Collector to get the duplication rating of a system from Sigrid."""

    RATING = "duplication"
    RATING_NAME = "duplication"

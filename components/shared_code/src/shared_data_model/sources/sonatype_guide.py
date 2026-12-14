"""Sonatype Guide source."""

from pydantic import HttpUrl

from shared_data_model.meta.entity import Entity, EntityAttribute, EntityAttributeType
from shared_data_model.meta.source import Source
from shared_data_model.parameters import Days, PrivateToken

SONATYPE_GUIDE = Source(
    name="Sonatype Guide",
    description="Sonatype Guide provides open source software component intelligence, such as known vulnerabilities, "
    "and recommendations for choosing better components.",
    documentation={
        "usage": """When using Sonatype Guide as source, the usage is the number of credits used in the
configured number of days, including today, rounded up to a whole number. Usage is measured for the account of the
personal access token.""",
    },
    url=HttpUrl("https://guide.sonatype.com"),
    parameters={
        "private_token": PrivateToken(
            name="Personal access token",
            help_url=HttpUrl(
                "https://help.sonatype.com/en/using-guide-personal-access-tokens-with-oss-index-api-integrations.html"
                "#creating-a-guide-personal-access-token"
            ),
            mandatory=True,
            metrics=["usage"],
        ),
        "lookback_days": Days(
            name="Number of days to look back for measuring usage",
            help="The usage is the number of credits used in the number of days configured, including today.",
            default_value="30",
            metrics=["usage"],
        ),
    },
    entities={
        "usage": Entity(
            name="day",
            attributes=[
                EntityAttribute(name="Date", type=EntityAttributeType.DATE),
                EntityAttribute(name="Daily usage", help="Credits used on this date", type=EntityAttributeType.FLOAT),
                EntityAttribute(
                    name="Cumulative usage",
                    help="Credits used in the look back period up to and including this date",
                    type=EntityAttributeType.FLOAT,
                ),
                EntityAttribute(
                    name="Peak day",
                    help="Whether this date has the highest daily usage in the look back period",
                    type=EntityAttributeType.BOOLEAN,
                ),
            ],
        )
    },
)

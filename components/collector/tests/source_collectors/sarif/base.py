"""Base class for SARIF JSON collector unit tests."""

from typing import ClassVar

from tests.source_collectors.source_collector_test_case import SourceCollectorTestCase


class SARIFJSONTestCase(SourceCollectorTestCase):
    """Base class for SARIF JSON unit tests."""

    SOURCE_TYPE = "sarif_json"
    VULNERABILITIES_JSON: ClassVar[dict[str, list]] = {
        "runs": [
            {
                "tool": {
                    "driver": {
                        "rules": [
                            {
                                "id": "CVE-2019-18276",
                                "shortDescription": {"text": "CVE-2019-18276"},
                                "fullDescription": {"text": "An issue was discovered ..."},
                                "helpUri": "https://avd.aquasec.com/nvd/cve-2019-18276",
                            },
                        ],
                    },
                },
                "results": [
                    {
                        "ruleId": "CVE-2019-18276",
                        "ruleIndex": 0,
                        "level": "warning",
                        "message": {
                            "text": "Package: bash\nInstalled Version: 5.0-6ubuntu1.1\nVulnerability ...",
                        },
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {
                                        "uri": "docker.io/ictu/quality-time_database",
                                        "uriBaseId": "ROOTPATH",
                                    },
                                    "region": {"startLine": 1},
                                },
                            },
                        ],
                    },
                    {
                        "ruleIndex": 0,
                        "level": "note",
                        "message": {
                            "text": "Package: bash\nInstalled Version: 5.0-6ubuntu1.1\nVulnerability ...",
                        },
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {
                                        "uri": "docker.io/ictu/quality-time_server",
                                        "uriBaseId": "ROOTPATH",
                                    },
                                    "region": {"startLine": 1},
                                },
                            },
                        ],
                    },
                ],
            },
        ],
    }

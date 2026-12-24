Feature: metric issues
  Creating, editing, and removing metric issues

  Background: the client is logged in and a report with a subject exists
    Given a logged-in client
    And an existing report
    And an existing subject
    And an existing metric with issue_ids "123"
    And an existing source
    And the collector has measured "42"

  Scenario: valid issue tracker and metric with issue (also set the same attribute twice to test idempotency)
    When the client changes the report tracker_type to "jira"
    And the client changes the report tracker_url to "https://jira"
    And the client changes the report tracker_url to "https://jira"
    And the collector measures issue '123' status 'Completed'
    Then the issue status name is 'Completed'
    And the issue status connection_error is 'None'
    And the issue status parse_error is 'None'

  Scenario: invalid issue tracker type
    When the client changes the report tracker_type to "this-source-is-no-issue-tracker"
    And the client changes the report tracker_url to "https://jira"
    And the client changes the report tracker_username to "jadoe"
    And the client changes the report tracker_password to "secret"
    Then the issue status name is 'None'
    And the issue status landing_url is 'None'
    And the issue status connection_error is 'None'
    And the issue status parse_error is 'None'

  Scenario: issue tracker options are missing because there's no (mock) Jira in our feature test setup
    When the client retrieves the issue tracker options
    Then the issue tracker options are missing

  Scenario: issue tracker options are missing because the report does not exist
    When the client retrieves a non-existing report's issue tracker options
    Then the server returns a 404

  Scenario: issue id suggestions
    When the client changes the report tracker_type to "jira"
    And the client changes the report tracker_url to "https://jira"
    Then the issue id suggestions are missing

  Scenario: issue tracker suggestions are missing because the report does not exist
    When the client retrieves a non-existing report's issue tracker suggestions
    Then the server returns a 404

  Scenario: creating a new issue without an issue tracker
    When the client opens a new issue
    Then the new issue response error is 'Issue tracker has no URL configured.'

  Scenario: creating a new issue in an incompletely configured Jira
    When the client changes the report tracker_type to "jira"
    And the client changes the report tracker_url to "https://jira"
    And the client opens a new issue
    Then the new issue response error is 'Issue tracker has no project key configured.'

  Scenario: creating a new issue in a fully configured Jira with API-version v2 (the default)
    When the client changes the report tracker_type to "jira"
    And the client changes the report tracker_url to "https://jira"
    And the client changes the report tracker_project_key to "KEY"
    And the client changes the report tracker_issue_type to "Task"
    And the client opens a new issue
    Then the new issue response error is 'Failed to resolve'

  Scenario: creating a new issue in a fully configured Jira with API-version v3
    When the client changes the report tracker_type to "jira"
    And the client changes the report tracker_api_version to "v3"
    And the client changes the report tracker_url to "https://jira"
    And the client changes the report tracker_project_key to "KEY"
    And the client changes the report tracker_issue_type to "Task"
    And the client opens a new issue
    Then the new issue response error is 'Failed to resolve'

  Scenario: creating a new issue in an incompletely configured GitLab
    When the client changes the report tracker_type to "gitlab"
    And the client changes the report tracker_url to "https://gitlab.invalid"
    And the client opens a new issue
    Then the new issue response error is 'Issue tracker has no project key configured.'

  Scenario: creating a new issue in a fully configured GitLab
    When the client changes the report tracker_type to "gitlab"
    And the client changes the report tracker_url to "https://gitlab.invalid"
    And the client changes the report tracker_project_key to "group/project"
    And the client changes the report tracker_issue_type to "issue"
    And the client opens a new issue
    Then the new issue response error is 'Failed to resolve'

  Scenario: GitLab issue identifiers without project are expanded to full references
    When the client changes the report tracker_type to "gitlab"
    And the client changes the report tracker_project_key to "group/project"
    And the client changes the metric issue_ids to "42, other/project#1"
    Then the metric issue_ids is "group/project#42, other/project#1"

  Scenario: completing all issues ignores the accepted technical debt, adding a new issue unignores it
    When the client changes the metric accept_debt to "True"
    And the client changes the metric debt_target to "100"
    Then the metric status is "debt_target_met"
    When the collector measures '42' with issue '123' status 'Completed'
    Then the metric status is "target_met"
    When the client changes the metric issue_ids to "123,124"
    Then the metric status is "debt_target_met"

  Scenario: change issue tracker type of non-existing report
    When the client changes a non-existing report tracker_type to "jira"
    Then the server returns a 404

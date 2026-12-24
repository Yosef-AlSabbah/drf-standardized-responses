# Security policy

## Supported versions

Security fixes go into the latest release. There are no backports to older minor
versions, so please keep up to date.

| Version | Supported |
| --- | --- |
| Latest 0.x release | Yes |
| Older releases | No |

## Reporting a vulnerability

**Please do not open a public issue.** Use GitHub's private reporting instead: go to
the repository's
[Security tab](https://github.com/Yosef-AlSabbah/drf-standardized-responses/security)
and choose **Report a vulnerability**.

Include the version, the settings involved, and the smallest view that shows the
problem.

## What to expect

- An answer within 7 days.
- An assessment, and a plan if the report is accepted, within 14 days.
- A fix released before the details are published, and credit in the advisory if you
  want it.

This is a volunteer project, so these are goals, not guarantees.

## Scope

In scope is anything this package does that weakens an application using it. For
example:

- an error response that reveals details of an unexpected exception
- an error, or a failed transaction, hidden from the application
- a response header or body that a client can control in a harmful way

Out of scope:

- vulnerabilities in Django, Django REST Framework or Python; report those to their
  projects
- text your own code puts in a response, such as the message of an exception you raise

# KO Pulse Security Policy

## Reporting a security issue

Email the maintainer privately at hi@kamilolczyk.com with the subject
“KO Pulse security report”. Please do not open a public issue or pull
request for an unresolved security problem.

Describe what you noticed, which version or commit is affected (if known),
and the potential impact. If you include logs or screenshots, remove tokens,
private repository names, and personal information first.

## Exposed credentials

If a token you control has been exposed, revoke it immediately. If a
workflow uses that token, update its GitHub Actions secret with a
replacement. Deleting the token from a file or log does not revoke it.
Never send the token itself in a report.

## Supported version

Security fixes are made on the `main` branch. Please report suspected
issues even if you are unsure whether they affect the latest revision.

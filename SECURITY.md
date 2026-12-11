# Security

## Supported versions

Fixes go into the latest release only.

## Reporting a vulnerability

Please do not open a public issue. Report it privately through GitHub: on the
repository's **Security** tab, choose **Report a vulnerability**. The aim is to reply
within a week and to credit you in the release notes if you would like that.

aset has no runtime dependencies and does no input or output of its own, so the most
likely issues are crashes or excessive memory or CPU use on crafted input. `recover`
slows down quickly as more pieces may be wrong, as its documentation says; call it only
with as many spare clocks as you are prepared to search through.

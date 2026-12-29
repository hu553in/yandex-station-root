# Security policy

## Reporting a vulnerability

Private vulnerability reporting is enabled. Report security vulnerabilities through
[GitHub Security Advisories](https://github.com/hu553in/yandex-station-root/security/advisories/new).
Do not open public issues or pull requests for undisclosed security bugs.

Include reproduction steps, affected files or commands, and impact. Do not include `config.mk`,
`private/` contents, local paths, local IPs, or a real `device_id`.

Use the [issue forms](https://github.com/hu553in/yandex-station-root/issues/new/choose) for ordinary
setup failures. Post compatibility reports in
[issue #10](https://github.com/hu553in/yandex-station-root/issues/10).

## Out of scope

Do not report these items as vulnerabilities:

- Unauthenticated network ADB on port 5555. That behavior comes from the tested Yandex Station
  firmware and is documented in [README.md](README.md). Keep port 5555 inside a trusted LAN.
- The bundled `certs/issuer.pem` and `certs/issuer.key` files. They are public compromised CA
  material from an upstream disclosure. Never import these files into any trust store.
- Running this kit on unsupported Station models or firmware builds, or modifying firmware outside
  the documented workflow.

# 0002. OTA integrity is not OTA authenticity

- Status: accepted
- Date: 2026-12-06
- Deciders: Wed, 阿福
- Related: `skills/connectivity-and-deployment/scripts/scaffold_ota.py`,
  `docs/research/skill-review-2026-12-06.md`

## Context

The self-hosted OTA scaffold now:

- selects a `.bin` release asset,
- requires a GitHub `sha256:` digest,
- hashes the stream while flashing,
- refuses a missing or mismatched digest,
- validates after WiFi and time sync,
- rolls back a pending image when the runtime check fails.

That proves the bytes arrived intact. It does not prove who produced them. A
compromised GitHub token, release, or TLS endpoint can serve a different image
with a matching digest.

## Decision

Keep SHA-256 as the scaffold's integrity gate. Do not add an ad-hoc signature
scheme to the scaffold. A production device needs one of:

- signed firmware images verified by a bootloader or secure boot, with keys
  outside the repository and a rotation/revocation plan;
- vendor secure boot with signed app images and a measured recovery path;
- a hardware root of trust and an authenticated update manifest.

Document the gap in every OTA answer. The scaffold's README says it is not a
signed-update or secure-boot implementation.

## Consequences

Positive:

- The scaffold stays small and compiles on Arduino-ESP32.
- Integrity failures are caught before boot.
- No key material is invented or embedded.

Negative:

- A compromised release channel is not detected.
- Users who need authenticity must add a separate bootloader/signing design.
- The digest field depends on the GitHub API; a missing digest refuses install.

## Alternatives considered

1. **Embed an Ed25519 public key and sign release assets.** Rejected for now:
   key generation, storage, rotation, and recovery are a product decision, and
   a scaffold that generates keys invites insecure defaults.
2. **Use HTTPS only.** Rejected: TLS authenticates the endpoint, not the
   release author or the build.
3. **Disable digest checks for old releases.** Rejected: a missing digest must
   fail closed, not silently downgrade.

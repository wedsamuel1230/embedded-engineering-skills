---
name: secure-update-and-keys
description: Own signing, secure boot, key storage, anti-rollback, and key provisioning for embedded firmware updates. Use when a device receives updates it must authenticate, when keys must be stored or provisioned, or when a rollback path must resist downgrade attacks.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - signed firmware update
    - secure boot and root of trust
    - where do I store the signing key
    - anti-rollback and version counter
    - key provisioning in production
    - is this update path actually secure
---

# Secure Update and Keys

An update path is secure when an attacker with flash access cannot install a
different image, cannot downgrade to a vulnerable one, and cannot extract the key
that proves authorship. Transport security does none of those things.

Read `../../docs/arduino-skill-contract.md` first. OTA transport and rollback
mechanics belong to `connectivity-and-deployment`; this skill owns the trust.

## Audit the design

```bash
python3 scripts/update_matrix.py --input update.json --output build/update-matrix.md
python3 scripts/update_matrix.py --example --strict
```

The tool checks seven controls — image authenticity, boot chain integrity, key
custody, rollback protection, recoverability, transport integrity, and
provisioning discipline — and rejects plain NVS or firmware-source key storage
outright. It also refuses to treat an untested rollback as a control.

## Controls, in order of leverage

1. **Root of trust in immutable hardware.** A key digest fused at manufacture,
   verified by ROM before your code runs. A key in flash protects nothing.
2. **Signature over the whole image.** Header, payload, and metadata; not a
   checksum and not a hash of a subset.
3. **One-way version counter for anti-rollback**, stored where the application
   cannot rewrite it. Without it, "secure boot" happily boots last year's
   vulnerable image.
4. **Key custody.** Signing happens in an HSM or an offline machine. The build
   agent holds no private key, and the provisioning jig logs unit ids, never keys.
5. **Recovery that does not weaken the above.** A recovery image must still be
   signed; a "factory mode" that accepts unsigned images is a permanent bypass.

Reference implementations to read before writing your own: MCUboot
(`https://docs.mcuboot.com/`), ESP-IDF Secure Boot v2
(`https://docs.espressif.com/projects/esp-idf/en/latest/esp32c6/security/secure-boot-v2.html`),
and NIST SP 800-193 for platform firmware resiliency
(`https://csrc.nist.gov/pubs/sp/800/193/final`).

## Rollback record

Every fleet update needs a row per unit: current version, target version,
signature verified, boot accepted, rollback executed, unit id. Without that
record, a rollback is an anecdote. The matrix generator prints the required
columns.

## Provisioning

1. Generate the signing key offline or in an HSM; never on a build agent.
2. Burn or fuse the public digest once per unit; record it against the unit id.
3. Verify readout protection and debug lock **after** provisioning.
4. Verify the first boot accepts a signed image and rejects an unsigned one.
5. Confirm the version counter rejects a lower version.
6. Document the recovery path for a unit that fails to boot after an update.

## Not this skill

- Not `connectivity-and-deployment`: that skill owns OTA transport, partition
  slots, and rollback mechanics.
- Not `fault-and-boot-recovery`: that skill owns a bricked unit; this skill owns
  the policy that must survive recovery.
- Not `safety-hazard-analysis`: functional safety is a separate integrity
  argument.
- Not a certificate authority: this skill designs and audits controls; an
  external audit is what certifies them.

## Verification

State which controls are configured, which are tested on hardware, and which are
absent. Signature rejection, secure boot state, version-counter behavior, and
recovery acceptance are hardware/deployment evidence; a configuration file is
not.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.

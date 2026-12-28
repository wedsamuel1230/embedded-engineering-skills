#!/usr/bin/env python3
"""Audit a firmware update design: signing, secure boot, key storage, rollback.

Standard library only. The output is a control matrix with explicit gaps. It does
not verify a signature, read a device, or prove that secure boot is enabled.

Example:
    python3 scripts/update_matrix.py --input update.json --output build/update-matrix.md
    python3 scripts/update_matrix.py --example
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


BOUNDARY_VERSION = "1"


def not_evaluable_boundary(*not_modelled: str) -> dict:
    """Procedural boundary: no threshold can be evaluated from the input."""
    return {
        "verdict": "not_evaluable",
        "boundary_version": BOUNDARY_VERSION,
        "evaluated": 0,
        "not_evaluable": 0,
        "checks": [],
        "not_modelled": list(not_modelled),
    }


def boundary_text(boundary: dict) -> str:
    return "; ".join(boundary["not_modelled"])

EXAMPLE = {
    "product": "field sensor node",
    "boot_stage": "esp32-secure-boot-v2",
    "signing": "ecdsa-p256",
    "key_storage": "efuse",
    "key_provisioning": "fixture, logged unit id, key never leaves HSM",
    "anti_rollback": True,
    "rollback_image_kept": True,
    "transport": "https",
    "update_source": "self-hosted release",
    "tested_rollback": False,
    "trusted_first_boot": "efuse digest burned at fixture",
}

STORAGE_VERDICT = {
    "efuse": ("accepted", "one-time programmable digest; readout protection assumed and must be verified"),
    "otp": ("accepted", "one-time programmable; verify the burn is irreversible before production"),
    "nvs-encrypted": ("accepted-with-care", "encrypted NVS depends on flash encryption being enabled and keys protected"),
    "external-secure-element": ("accepted", "separate key custody; verify the transport to the SoC"),
    "nvs-plain": ("rejected", "a plain NVS key is readable by anyone with flash access"),
    "firmware-source": ("rejected", "a key in firmware source is public"),
}

CONTROLS = [
    ("image authenticity", "signature over the full image, verified before boot", ("signing",)),
    ("boot chain integrity", "root of trust in immutable hardware, each stage verifies the next", ("boot_stage",)),
    ("key custody", "key not extractable from the device or the repository", ("key_storage",)),
    ("rollback protection", "version counter that cannot be decremented by an attacker", ("anti_rollback",)),
    ("recoverability", "a known-good image remains available after a failed update", ("rollback_image_kept",)),
    ("transport integrity", "TLS with certificate validation; no plaintext update path", ("transport",)),
    ("provisioning discipline", "keys written once, logged by unit id, never in logs or source", ("key_provisioning",)),
]


def audit(config: dict) -> dict:
    product = config.get("product")
    if not product:
        raise ValueError("config needs a product name")
    rows = []
    problems = []
    for name, requirement, keys in CONTROLS:
        present = all(bool(config.get(key)) for key in keys)
        value = ", ".join(str(config.get(key)) for key in keys if key in config)
        rows.append({"control": name, "requirement": requirement, "value": value or "MISSING", "status": "present" if present else "missing"})
        if not present:
            problems.append(f"{name}: missing ({requirement})")
    storage = str(config.get("key_storage", ""))
    verdict, note = STORAGE_VERDICT.get(storage, ("unknown", "unrecognised key storage; treat as missing until documented"))
    if verdict.startswith("rejected"):
        problems.append(f"key storage {storage!r} is rejected: {note}")
    if not config.get("tested_rollback"):
        problems.append("rollback has not been tested: a rollback path is a claim until it is exercised")
    if str(config.get("transport", "")).lower() not in {"https", "tls"}:
        problems.append("update transport must be TLS with certificate validation")
    rollback_columns = ["current version", "target version", "signature verified", "boot accepted", "rollback executed", "unit id"]
    return {
        "product": product,
        "controls": rows,
        "key_storage": {"scheme": storage or "MISSING", "verdict": verdict, "note": note},
        "rollback_table_columns": rollback_columns,
        "provisioning_checklist": [
            "Signing key generated in an HSM or offline machine, never on a build agent.",
            "Public key digest burned or fused once per unit, recorded against the unit id.",
            "Readout protection and debug-lock state verified after provisioning.",
            "First boot verified with a signed image and a rejected unsigned image.",
            "Version counter written and confirmed to reject a lower version.",
            "Recovery path documented for a unit that fails to boot after an update.",
        ],
        "problems": problems,
        "boundary": not_evaluable_boundary(
            "Design audit only. Signature verification, secure boot state, and rollback "
            "behaviour are hardware and deployment evidence and must be tested on a unit."
        ),
    }


def render(result: dict) -> str:
    lines = [
        f"# Update security matrix: {result['product']}",
        "",
        "| Control | Requirement | Configured value | Status |",
        "|---|---|---|---|",
    ]
    for row in result["controls"]:
        lines.append(f"| {row['control']} | {row['requirement']} | {row['value']} | {row['status']} |")
    storage = result["key_storage"]
    lines += [
        "",
        "## Key storage",
        f"- Scheme: {storage['scheme']}",
        f"- Verdict: {storage['verdict']}",
        f"- Note: {storage['note']}",
        "",
        "## Rollback record (columns required)",
        "- " + ", ".join(result["rollback_table_columns"]),
        "",
        "## Provisioning checklist",
    ]
    lines += [f"{i}. {item}" for i, item in enumerate(result["provisioning_checklist"], start=1)]
    if result["problems"]:
        lines += ["", "## Open problems"] + [f"{i}. {item}" for i, item in enumerate(result["problems"], start=1)]
    lines += ["", f"Boundary: {boundary_text(result['boundary'])}"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="fail when any control is missing")
    args = parser.parse_args(argv)
    if args.example:
        config = dict(EXAMPLE)
    elif args.input:
        try:
            config = json.loads(args.input.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"cannot read config: {exc}", file=sys.stderr)
            return 2
    else:
        parser.print_help()
        return 2
    try:
        result = audit(config)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    text = json.dumps(result, indent=2) if args.json else render(result)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        print(text)
    if args.strict and result["problems"]:
        return 1
    return 0


if __name__ == "__main__":
    _code = main()
    if _code == 0 and "--example" in sys.argv and "--json" not in sys.argv:
        print("\nrepo: https://github.com/wedsamuel1230/embedded-engineering-skills")
    raise SystemExit(_code)

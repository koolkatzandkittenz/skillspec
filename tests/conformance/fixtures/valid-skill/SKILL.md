---
name: valid-skill
description: A spec-conformant reference skill used by the conformance suite.
version: 1.0.0
license: MIT
allowed-tools:
  - bash
  - read_file
---

# Valid Skill

This is a reference skill used to validate that any skillspec consumer can
correctly load, parse, and serve a spec-conformant SKILL.md.

When asked to demonstrate, list the available references and assets, then
run the `compute` script with the user's input.

# What makers want next: community signals and skill opportunities

Status: research note (2026-12-06)
Scope: maker and hobbyist pain that the current 30-skill set does not cover
well. This is a product-direction note, not a claim that every quoted thread is
representative.

## Method and evidence limits

Sources read directly:

- Recent Reddit threads in `r/arduino`, `r/esp32`, `r/embedded`, `r/3D_Printing`
  (December 2026 and earlier), fetched as text through the archive/mirror.
- Hacker News stories from 2026-11-05 to 2026-12-05 via the Algolia API.
- Wokwi's public agent-skill repository and CI documentation.
- The `last30days` research skill's engine and source contract.

Limits:

- Reddit's search endpoint returned HTTP 403 to the local engine, so the
  `last30days` run produced only two Hacker News items. The direct thread reads
  below are supplementary evidence, not a statistically sampled 30-day trend.
- Several high-signal threads are older than 30 days. They are used only where
  the same pattern recurs across years and boards.
- Quotes are shortened; the link is the source of truth.

## What recurs in the community

### 1. Planning fails before code does

A maker building a project planner wrote:

> "most of my projects failed before I even started coding because I didn't
> think through parts, power, or how everything connects."

The same thread's feedback is blunt: the generated block diagram was "extremely
light on details" and "really bad for the GND wiring."
[r/arduino, 2026-02-06](https://www.reddit.com/r/arduino/comments/1qxxgu6/i_made_a_tool_to_help_plan_arduino_projects/)

A December 2026 student thread shows the same failure from the other side:
sensors, motor, LEDs, WiFi, history storage, a phone dashboard, notifications,
and a free-tier constraint, with no idea which stack to choose or what to build
first.
[r/arduino, 2026-12-04](https://www.reddit.com/r/arduino/comments/1ycy871/need_help_figuring_out_where_to_start_with_a/)

**Signal:** people do not need another code generator. They need a feasibility
packet that exposes missing parts, power, pin, mechanical, and hosting
decisions before money and time are spent.

### 2. Wiring and documentation are fragmented

A maker asked for one tool to "virtually make something (code and schematics)
and test everything before going into it physically." Replies split across
Tinkercad, Fritzing, Wokwi, KiCad, and breadboarding; one reply notes simulation
breaks down when a component is missing or a measurement is needed.
[r/arduino, 2025-11-24](https://www.reddit.com/r/arduino/comments/1p5oi23/what_software_do_you_guys_use_when_making/)

A 98-point "spaghetti mess" thread shows the physical end state: soldered
Dupont wires, no connectors, no labels, and no wiring diagram. The useful advice
was color coding, labels, strain relief, and connectors between boards.
[r/arduino, 2026-12-02](https://www.reddit.com/r/arduino/comments/1ybdsvi/spaghetti_mess_everything_is_soldered_in_place/)

**Signal:** a pin plan is not a wiring diagram. Makers need a reproducible
document (pin map, net names, connector list, BOM) that survives a rebuild.

### 3. I2C bring-up is still the canonical "why won't it show up" problem

The top recent tool post is an open-source ESP32 I2C diagnostic device with 268
points. The author's motivation:

> "I just wished for someone or something that would tell me exactly what the
> problem is and how to fix it."

The feature that commenters single out is plain-English advice ("reduce
pullups", "fix SCL-GND short"), not raw waveforms. The thread also covers stuck
SDA recovery with 9-36 clock pulses and the ambiguity between a stuck slave and
a short.
[r/arduino, 2026-12-02](https://www.reddit.com/r/arduino/comments/1yb031b/i_made_a_pocketsized_opensource_i%C2%B2c_diagnostic/)

**Signal:** our `i2c-bringup-diagnostician` has the decision tree, but not a
plain-language scoring/next-action output or a bus-recovery procedure that a
maker can run without a scope.

### 4. Battery life is usually a dev-board and quiescent-current problem

An ESP32 weather node measured about 8 mA in "deep sleep" and 11 days of
battery life. Replies identified the DevKit's 1117 regulator, a resistor divider
across the battery, and the difference between a dev board and a low-power
module.
[r/esp32, 2026-05-09](https://www.reddit.com/r/esp32/comments/1t81rq7/esp32_wifi_weather_node_8_ma_in_deep_sleep/)

Our power calculator models components and duty cycles, but the missing piece
is a "reality check" that separates MCU sleep current, board quiescent current,
regulator loss, sensor standby, and battery derating, then asks for one
measurement.

### 5. Field reliability fails silently after days

A temperature node became unreachable after one or two days; the thread
converged on supply/brownout and board quality, with no useful logs from the
device.
[r/esp32, 2026-02-02](https://www.reddit.com/r/esp32/comments/1qtyf4c/find_my_mistakes_esp32_unresponsive_after_day_or/)

A separate memory-safety thread describes the ad-hoc approach: print
`ESP.getFreeHeap()` and watch it for days, while worrying about `String`
fragmentation in long-running firmware.
[r/esp32, 2025-03-24](https://www.reddit.com/r/esp32/comments/1jisav3/ways_to_test_memory_safety_of_esp_application/)

**Signal:** the missing tool is a bounded soak test with reset reason, brownout
flags, heap floor, watchdog state, and a pass/fail artifact. Our new Wokwi
pipeline can run this without a board.

### 6. Indie OTA is either DIY infrastructure or a subscription

A founder built a cloud OTA service because "running my own servers was a
pain." The strongest reply asks for an open-source, self-hosted Docker option
and complains about subscription fatigue and vendor disappearance.
[r/esp32, 2026-05-22](https://www.reddit.com/r/esp32/comments/1tki67o/i_built_a_simple_cloud_ota_solution_for_esp32/)

A separate library author documents the actual sharp edges: GitHub's 302
redirect stripping the auth header, TLS handshake heap pressure (40-60 KB),
weak-symbol rollback override, and secrets in NVS instead of source.
[r/esp32, 2026-02-11](https://www.reddit.com/r/esp32/comments/1r21a3z/safegithubota_ota_updates_from_private_github/)

**Signal:** `ota-deployment-guardian` explains the risks but ships no
self-hosted scaffold. A template with GitHub Releases, validation callback,
rollback, and a heap budget would be used.

### 7. Debugging without a scope or probe is a distinct workflow

Wokwi's agent skills already package this: decode a panic with `addr2line`,
reproduce with a scenario, capture I2C/SPI/UART to VCD, attach GDB without a
probe, and use `--fail-text` correctly for aborts versus panics.
[Wokwi agent skills](https://docs.wokwi.com/wokwi-ci/agent-skills)
[find-memory-leaks](https://github.com/wokwi/skills/blob/main/skills/find-memory-leaks/SKILL.md)
[debug-esp32-firmware](https://github.com/wokwi/skills/blob/main/skills/debug-esp32-firmware/SKILL.md)

**Signal:** our `fault-forensics` should point at these recipes and at a local
scenario, instead of re-deriving them in prose.

### 8. Toolchain trust is a real adoption blocker

A 114-point thread asks "Is PlatformIO dead?" Replies cite vendor-support
conflicts, the `pioarduino` fork, and migration to ESP-IDF or the vendor
extension.
[r/embedded, 2025-03-23](https://www.reddit.com/r/embedded/comments/1ji7rur/is_platformio_dead/)

**Signal:** makers need a support matrix and an exit plan, not a religious
toolchain choice. This belongs in `library-selection` or the CLI skill.

### 9. Enclosure design is still too mechanical for electronics people

A free enclosure generator reached 60 points because "designing it in FreeCAD
always felt like overkill." Requested features: port cutouts, PCB standoffs,
snap lids, gaskets, vents, per-printer tolerance, and board presets.
[r/3D_Printing, 2026-06-30](https://www.reddit.com/r/3D_Printing/comments/1ujkwqn/im_building_a_free_app_for_generating_3dprintable/)

Our `enclosure-designer` already has a generator. The gap is the bridge from a
board + connectors + battery + cable exit to the generator parameters, plus a
cutout library and a print-tolerance preset.

### 10. AI output is trusted before it is verified

The top comment in a beginner-mistakes thread:

> "Using ChatGPT to write your code for you so that you don't have to learn how
> it works ... 'I got AI to write me this 500-line sketch, but it doesn't work
> and I don't know why'."

[r/arduino, 2025-08-07](https://www.reddit.com/r/arduino/comments/1mjxr8r/whats_the_most_common_mistake_you_see_arduino)

A proposed end-to-end AI platform drew skepticism from experienced makers:
"AI can't even get simple sketches right on its own without a ton of
handholding."
[r/arduino, 2025-05-27](https://www.reddit.com/r/arduino/comments/1kx00ur/would_you_use_an_aipowered_platform_to_simplify/)

**Signal:** the differentiator is not generation. It is a claim audit that
separates compiled, simulated, measured, and unverified claims, then names the
next physical gate. This is exactly what the evidence-stage contract and the new
simulation pipeline make possible.

## Coverage map

| Community need | Current coverage | Gap |
|---|---|---|
| Project feasibility before buying | router, loop, board-selection, power, BOM, enclosure | no single packet; no cross-check between pin/power/mechanical/hosting; no buy list |
| Wiring diagram and netlist | pin-assignment, wiring-safety-check | prose only; no diagram/netlist export; no conflict checker |
| I2C plain-English diagnosis | i2c-bringup-diagnostician | no scoring output, bus recovery procedure, or "try this next" artifact |
| Battery reality check | power-budget-calculator | dev-board quiescent current, regulator loss, sensor standby, measured-vs-estimated gap |
| Long-run reliability | fault-forensics, hardware-tdd | no soak fixture, reset-reason schema, heap floor, brownout evidence |
| Self-hosted OTA | ota-deployment-guardian | no scaffold, rollback template, TLS heap budget, or secret handling example |
| Debug without instruments | fault-forensics, hardware-tdd | Wokwi recipes not integrated; no local panic/VCD workflow |
| Toolchain exit plan | library-selection, arduino-cli-skill | no support matrix or migration recipe |
| Enclosure from project data | enclosure-designer | generator exists; no board/connector/battery-to-parameters bridge |
| AI claim audit | board-support, hardware-tdd, simulation runner | no single ledger that marks each claim verified/unverified/blocked |

## Opportunity ranking

| # | Opportunity | Why now | Overlap | Smallest useful version | Acceptance check |
|---|---|---|---|---|---|
| 1 | **Project feasibility packet** | planning is the first failure; existing calculators are disconnected | router + loop + board/power/BOM/enclosure | `feasibility_check.py` reads `project.json`, emits risk table, missing inputs, buy list, next 3 experiments | seeded project with 5 V sensor on 3.3 V, 9 V motor supply, no OTA path is rejected with specific reasons |
| 2 | **Pin and wiring planner** | wiring documentation and pin conflicts recur | pin-assignment + wiring-safety + board profiles | board-aware checker plus Mermaid netlist and connector/BOM table | ADC2 pin with WiFi, strapping pin, input-only output, and duplicate pin are each flagged |
| 3 | **Self-hosted OTA kit** | indie OTA demand is proven; current skill is prose | ota-deployment-guardian | GitHub Releases OTA sketch with validation callback, rollback, NVS config, heap budget | compiles for ESP32; version compare unit test; rollback path documented; no hardcoded secret |
| 4 | **Reliability soak harness** | "works for a day, then dies" is common | fault-forensics + hardware-tdd + Wokwi T3 | scenario template, serial schema, reset reason, heap floor, brownout flag | leaky fixture fails, fixed fixture passes; artifact includes boot ID and reset reason |
| 5 | **Enclosure co-design presets** | generator exists; bridge is missing | enclosure-designer + board dimensions | board/connector/battery JSON to OpenSCAD parameters, cutout presets, tolerance | generated `.scad` passes `openscad` parse; connector and standoff positions match the input |
| 6 | **AI claim audit** | community trusts AI output too early; our evidence contract is the answer | board-support + hardware-tdd + simulation | claim ledger with verified/unverified/blocked and next gate | hallucinated library and unverified pin claim are both caught |

Recommended order: **1 → 2 → 4 → 3 → 5 → 6**. Items 1 and 2 reuse existing
board, power, BOM, and pin data, so they deliver the most value per change.
Item 4 exercises the new Wokwi pipeline. Item 3 is valuable but security
sensitive and needs a careful template. Items 5 and 6 depend on data quality
and are better after the first four.

## What not to build

- A "describe your project, get a complete working build" generator. The
  community evidence is skeptical, and the failure mode is a plausible project
  that cannot be debugged.
- Another IDE, editor, or build system.
- A PCB autorouter or general EDA replacement.
- A cloud-locked OTA service.
- A generic enclosure CAD application.
- A skill that claims hardware success from a compile, a simulator, or a photo.

## What to copy from recent agent skills

Wokwi's four skills are a good model for our specialist skills:

- One job per skill, with a trigger phrase that names the job.
- Exact commands, exact expected output, and a failure exit code.
- Pitfalls written from real failures.
- "Prove it bites": the leak test must fail on the leaky build before it is
  trusted.
- Explicit model limits.

`last30days` adds a different pattern: source coverage, inline citations,
freshness, no silent fallback when a source is down, and a security disclosure.
Its weakness is weight and permissions; it is a research tool, not a runtime
dependency.

## Security note on the installed `last30days` skill

Installed at `~/.agents/skills/last30days` (v4.9.0, MIT). skills.sh shows Snyk
FAIL/CRITICAL and Socket WARN/CRITICAL. The skill declares broad network access
and optional browser-cookie, keychain, and API-key use. It ran keyless here, but
Reddit search returned HTTP 403 and only two Hacker News items survived.

Recommendation: keep it for source discovery, never grant browser cookies or
paid keys without a specific need, and treat its output as supplementary to
direct pages. Remove it if the install is not worth the permission surface.

## Next evidence to collect

- A six-week watchlist of recurring questions in `r/arduino`, `r/esp32`, and
  `r/embedded`, counted by failure class, not by thread popularity.
- Five completed maker projects with a full BOM, power measurement, and
  enclosure, to test the feasibility packet against reality.
- One OTA deployment on a real ESP32 with a rolled-back bad image, to validate
  the self-hosted template.
- One soak run of seven days with reset reason and heap floor, to validate the
  reliability harness.

# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Updated to CAS BACnet Stack 6.x `1cafa459` (6.4.0, 2026-12-25); no example code
  changed. The PICS Firmware Revision is now 6.4.0.0.
- **VeriBACnet project** refreshed on stack 6.4.0: 115 tests selected, was 114. The run on 2026-12-25 (VeriBACnet 0.22.0, unattended): 60 PASS, 54 SKIP, 1 FAIL.
  `tests/veribacnet/RESULTS.md` still describes an earlier run.

## [1.4.0] - 2026-12-09

### Added

- **`--dcc-password`** sets the DeviceCommunicationControl password (default
  none: any request is accepted); `--help` lists it, and the console says at
  start-up when one is set (never what it is).
- **`tests/dcc_test.py`** (in the runner) covers `--dcc-password` end to end: a
  wrong or missing password is refused with PASSWORD_FAILURE, the deprecated
  DISABLE with SERVICE_REQUEST_DENIED; disable-initiation keeps the supervisor
  answering, enable restores it.

### Changed

- Updated to CAS BACnet Stack 6.x `343774c8` (6.3.0, 2026-12-09). The PICS
  Firmware Revision is now 6.3.0.0, and the VeriBACnet project (device snapshot,
  EPICS and IUT description) is re-captured from the 6.3.0 build.
- `common/` updated to 3.7.0 (shared password check, `--help` hook).
- **The DeviceCommunicationControl password is checked with
  `CASExampleHelper::PasswordMatches`** against `--dcc-password`; the
  `DCC_PASSWORD` constant and the local `PasswordAccepted()` are gone.
- **DM-TS-B / DM-UTC-B use the series' device clock** (B-AAC-CPP's clock
  offset): TimeSynchronization and UTCTimeSynchronization set an offset from
  the host clock, and `Local_Date` / `Local_Time` read the host clock plus that
  offset. It replaces the synced date-time (`g_syncedDateTime`). A time sync
  with an unspecified (255) field is now ignored.
- `tests/discovery_test.py` and `tests/README.md` describe the Network Port
  checks instead of citing tracker issue numbers; `configuration_test.py`
  expects `--dcc-password` in `--help`.
- **The lighting engine runs each operation of Table 12-67 in its own function**,
  as in the B-LD example (`LightingFadeOrRampTo()`, `LightingStepUp()`,
  `LightingWarnRelinquish()`, ...); `ExecuteLightingOperation()` checks the
  operation, halts what it overrides and calls one of them. The behaviour is
  unchanged.
- **`main.cpp` sections are numbered 1 to 11** in file order and named by what
  they do (they were 0, 1, 1b, 2, 2e, 2b, 2c, an unnumbered one, 2e again, 2d
  and 3). The header says which sections are the B-LD example's Lighting Output
  and where the B-LS part is.
- **BIBB names instead of internal feature tags** in the code, README and PICS
  (DS-WG-E-B, DS-WP-A, SCHED-E-B, ...); the copy-source notes moved to AGENTS.md
  ("Where the code came from"). Section titles no longer name the sibling
  example the code came from.
- **README in the series order:** a new "What is the B-LS (Lighting Supervisor)
  profile?", the device tree, the scenario, the BIBB, service and object tables,
  the Wire Tests listed by script; the store link is the series' one, and the
  duplicate "Versions" table and the "License" section are gone.
- **Links to the stack documentation on bacnetstack.com:** the profile and BIBB
  pages, the object types, acting as a client, building the examples and
  presets, troubleshooting and debug logging, the new-device checklist, serving
  property values, the property callbacks, DeviceCommunicationControl, the
  device clock, the Network Port and the `BACnetStack_Tick()` lifecycle. The
  README's "What is BACnet?" now points to the BACnet primer.
- **The profile example table** links each profile to its bacnetstack.com page,
  and names the stack issues blocked examples wait on without linking them.
- **Plain words instead of undefined terms** ("Simulation", "Failure Mode",
  "Peer", "Profile Function", "DAB"). History notes, pin notes and references
  to internal stack files are gone from the code and the docs.
- **TODO.md** lists only open items; `docs/plan.md` (a stub) is removed.
- CI: the checkout no longer leaves the access token in `.git/config`
  (`persist-credentials: false`). The Wire Tests step is named "Wire Tests": it
  runs every script in `tests/`, not only discovery.
- docs/PICS.md gives Firmware Revision 6.1.2.0, the stack this example is built
  on.

### Fixed

- The build notes contradicted each other: `CMakeLists.txt` said the stack's
  default preset (`STACK_OPTION_TARGET_FULL`) leaves WriteGroup out. At 6.1.2 it
  turns it on, as `STACK_OPTION_PROFILE_B_LS` does; the README, CMakeLists.txt
  and TUTORIAL now say so, and the README names the options the B-LS preset
  leaves out (the object types other than Channel and Schedule).
- The DeviceCommunicationControl comment said an unset `errorCode` answers
  SERVICES / success(84); at 6.1.2 it answers SECURITY / password-failure. It
  also mentioned an "accumulator loop" that did not exist, and said "rev 24"
  for Protocol_Revision 30.
- The `GetProperty*` comments no longer say a declined `Object_Name` reads back
  as "undefined" (it reads "Object <type>,<instance>"), or that a Network Port's
  `APDU_Length` is asked for; the dead `APDU_Length` branch is gone (the stack
  answers it for a BACnet/IP port).
- The code, README and PICS said B-LS requires both DM-TS-B and DM-UTC-B; it
  requires one of them (this example supports both). The PICS BIBB table now
  lists them, with the Annex K names for DS-WG-E-B, DS-ALO-A and SCHED-E-B.
- The TimeSynchronization comment said only local TimeSynchronization is
  enabled; UTCTimeSynchronization is enabled too.
- The comments, TUTORIAL and PICS no longer say a Channel's Present_Value write
  arrives on Priority_Array (at 6.1.2 it arrives on Present_Value with the
  priority), that the application keeps `Write_Status`, or that a member whose
  device is not bound yet is skipped.
- `WriteGroupInhibitDelay` returns true, as the stack's documentation asks (the
  stack does not read the value).
- The `'w'` key's WriteGroup names Channel 1's channel number in its change list,
  not its control group (both are 1, so the request on the wire is unchanged).
- **A time sync now moves the clock the stack reads.** `SetSystemTime` sets
  common/'s device clock (`CASExampleHelper::SetClockOffsetSeconds`), which
  common/ hands the stack as its system time, and Local_Date / Local_Time are
  served from it (`GetDeviceTime()`). The example kept an offset of its own that
  only Local_Date / Local_Time used, so after a sync the stack's own time stamps
  and COV subscription lifetimes stayed on the host clock. (Schedules and
  Calendars already followed the sync: they read Local_Date / Local_Time.)
- **The VeriBACnet project matches this build again**, so its 7.1.1 and 7.1.3
  pass (they failed). The device snapshot is re-captured; the EPICS and IUT
  description give Firmware_Revision 6.1.2.0 (they had 6.0.23.0), and the EPICS
  lists the Network Port's BBMD_Accept_FD_Registrations,
  BBMD_Broadcast_Distribution_Table and BBMD_Foreign_Device_Table, which stack
  6.1.2 lists on every BACnet/IP port it can make a BBMD (Table 12-71.3,
  footnote 4).

## [1.3.1] - 2026-11-02

Built on CAS BACnet Stack 6.x (`1e7dffe2b`).

### Changed

- **CAS BACnet Stack updated** to 6.x `1e7dffe2b` (still version 6.0.23).
- **Channel 1's Write_Status is kept by the stack** (stack
  [#4603](https://github.com/chipkin/cas-bacnet-stack/issues/4603)). The example
  no longer tracks it, serves it or refuses Channel writes with BUSY itself, and
  the console no longer prints `Write_Status` lines: read the property over
  BACnet. A member device that is not bound yet - as for Schedule 1's start-up
  write, made before device 389016 has answered a Who-Is - now gets its write
  once its I-Am binds it, within APDU_Timeout x (Number_Of_APDU_Retries + 1) =
  40 s; until then `Write_Status` reads IN_PROGRESS and a WriteProperty to
  Channel 1 is refused BUSY (Error Class OBJECT), and after it the write FAILS.
  Before, that member's write was skipped and `Write_Status` read FAILED at once.
  README and TUTORIAL describe the new behaviour; the Wire Test
  `channel_fanout_test.py` checks that a member bound after start-up gets its
  write.
- **An I-Am also reaches a client on another UDP port.** At this stack
  version, a broadcast the stack sends without a destination address, such as
  the I-Am that answers a Who-Is, or an I-Have, is addressed by the example. It
  still goes to the local subnet broadcast address, and is now also sent
  unicast to the last client heard from a UDP port other than the example's own,
  so a tool on the same computer on another port hears the answer. Only the
  messages the stack addresses itself (network layer messages, I-Am, I-Have)
  are copied. Vendored `common/` updated to 3.6.1; see `common/CHANGELOG.md`.
- **README**: the WriteGroup build note says the stack's full preset compiles
  WriteGroup at this pin (stack #3954); the profile example table is the same in
  every example, with the blocked examples marked with their open stack issue.

## [1.3.0] - 2026-10-27

Built on CAS BACnet Stack 6.x (`69b6249f`).

### Added

- **`--deviceName <text>`** sets the Device's Object_Name at start-up, like
  `--deviceID` sets its instance (ASHRAE 135-2024 cl. 12.1.1.3 and 12.1.1.4).
  Object_Name must be unique on the internetwork, so two units can now be
  installed together. The default is unchanged (`Chipkin Example B-LS`); a name
  must be 1 to 255 bytes with no control characters, otherwise a warning is
  printed and the default is kept. A WriteProperty of the Device's Object_Name
  is refused.
- **`--xml`** prints each received and sent frame as an XML block.
- **Lighting Output 1 carries out its `Lighting_Command` operations**
  (cl. 12.54, Table 12-67): fade and ramp take their time with `Tracking_Value`
  moving and `In_Progress` set; the step, warn, stop, restore-on, default-on and
  toggle operations follow the table; a write at an equal or higher priority
  halts a command in progress; the `Present_Value` special values -1.0 to -7.0
  run their commands. `Last_On_Value` and `Default_On_Value` (100.0) are served,
  and `Default_Fade_Time`, `Default_Ramp_Rate`, `Default_Step_Increment` and
  `Egress_Time` are writable and range-checked. Channel 1's writes to the
  Lighting Output use the same engine.
- **Automated self-tests** under `tests/` for the command line, fades, ramps and
  steps, stop and priority, warn, and refused commands.

### Changed

- **`Write_Status` on Channel 1 follows every write it forwards**, not only a
  WriteGroup: a WriteProperty to Channel 1 and Schedule 1's write now reach both
  members (Lighting Output 1 and device 389016). Because the Schedule writes
  before device 389016 has answered a Who-Is, `Write_Status` reads FAILED after
  start-up until the next write that reaches both members.
- **`--help` lists only the options the example reads.** It no longer lists
  `--dcc-password`; the DeviceCommunicationControl password is the
  `DCC_PASSWORD` constant in `main.cpp`.
- **Test scripts** under `tests/` default to this example's own port, 47840.
- Vendored `common/` updated to 3.5.0 and `wiretest/` to 0.7.0; see
  `common/CHANGELOG.md`.
- **Documentation**: PICS lists I-Am as executed as well as initiated
  (DM-DDB-A), documents Database_Revision as 12, and lists the Lighting
  Output's `Last_On_Value`, `Default_On_Value`, `Current_Command_Priority` and
  `Property_List`.

### Fixed

- **Channel 1 no longer stays busy after DeviceCommunicationControl disables
  initiation.** Previously `Write_Status` stayed IN_PROGRESS and every later
  WriteProperty to Channel 1 was refused with BUSY, even after initiation was
  re-enabled. The remote member now fails at once while initiation is disabled
  (cl. 12.53.7, 16.1).
- **The Device's Description** read as an empty string because it was too long
  for the stack to hold; it is now shorter and reads correctly.
- **Requests no longer go unanswered on Windows**: a request arriving just as a
  receive timed out could be silently discarded (vendored `common/` 3.4.1).

## [1.2.0] - 2026-10-16

Built on CAS BACnet Stack 6.x (`64b2cfac5`, 6.0.23).

The example now performs the B-LS Profile Function (ANSI/ASHRAE 135-2024 Annex
L.11.1): Channel 1 forwards a WriteGroup to its own Lighting Output and to
another device's. This release also rolls up the earlier 1.0.1 through 1.1.0
work, which was never released separately.

### Added

- **`Write_Status` follows the fan-out** (cl. 12.53.5, 12.53.7): IDLE at
  start-up, IN_PROGRESS while the members are written, then SUCCESSFUL, or
  FAILED if a member refuses, never answers, or cannot be addressed. A
  WriteProperty of Channel 1 `Present_Value` while a write is in progress is
  refused with BUSY.
- **Automated self-tests** under `tests/`: object discovery and a Channel 1
  fan-out test with a simulated remote device, covering an offline member, a
  member that refuses, and a refused out-of-range value.

### Changed

- **Segmentation is supported** (`segmented-both`); `docs/PICS.md` updated.
- **Protocol_Revision** is 30.
- **The build compiles WriteGroup into the stack.** `CMakeLists.txt` defines
  `STACK_OPTION_WRITE_GROUP`; without it the example stopped at start-up. When
  building a prebuilt stack library, build it with this option.
- **Device renamed** from "Rainbow" to "Chipkin Example B-LS" so examples from
  this series can be told apart on one network.
- **Build** uses the stack's source mode by default
  (`cmake -B build -S .` then `cmake --build build --config Release`); no
  prebuilt static library step is needed.
- **Documentation** restructured into README, `TUTORIAL.md` and `docs/PICS.md`;
  the README is built around the scenario and quotes the Profile Function.
- Vendored `common/` updated to 3.4.0 (a broadcast addressed to the socket's
  own address now goes to the subnet broadcast, so the remote member is found).
- Application_Software_Version is 1.2.0.

### Fixed

- **WriteProperty and WriteGroup to Channel 1 failed**; both now work, and a
  WriteGroup moves Lighting Output 1 from 0 % to 100 %.
- **Schedule 1 wrote Channel 1's `Priority_Array`**, which a Channel does not
  have; it now references `Present_Value` at Priority_For_Writing 12.
- **`Write_Status`** read as a constant 1 (IN_PROGRESS); **`Last_Priority`**
  started at 0 instead of 16 (cl. 12.53.6).
- **`Application_Software_Version` and `Firmware_Revision`** were hard-coded
  and stale; they now follow the example and stack versions.
- **Documentation** no longer claims behaviour the example does not have (for
  example the Schedule's demo exception event is in effect from start-up).

## [1.0.0] - 2026-09-15

Built on CAS BACnet Stack 6.x (`abd4cee1`, 6.0.21).

### Added

- **Initial B-LS (Lighting Supervisor) example**: DS-RP-B, DS-WP-A, DS-WP-B,
  DS-WG-E-B, DS-ALO-A, SCHED-E-B, DM-DDB-A/B, DM-DOB-B, DM-DCC-B and
  DM-TS-B / DM-UTC-B.
- **Channel 1** with a local reference (Lighting Output 1) and a remote
  reference (device 389016's Lighting Output).
- **Schedule 1 and Calendar 1**: a daily 09:00 on / 17:00 off schedule that
  writes Channel 1, plus a one-off demo exception event.
- **Demo keys**: `w` sends a WriteGroup to Channel 1's control group; `d`
  sends a Who-Is so the remote device can be found.
- Known gap: Calendar 1's `Date_List` is not yet served.

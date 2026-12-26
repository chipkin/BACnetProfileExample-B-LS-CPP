# BACnet B-LS (Lighting Supervisor) - C++ example

A minimal, copy-paste-friendly example showing how to implement the BACnet
**B-LS (Lighting Supervisor)** device profile in C++ using the
[CAS BACnet Stack](https://store.chipkin.com/services/stacks/bacnet-stack).
It listens on **BACnet/IP (UDP 47808)**, answers **ReadProperty** and
**WriteProperty** requests, is discoverable via **Who-Is / I-Am**, and runs one
**Channel** the way a lighting supervisor does: one **WriteGroup** request (or a
WriteProperty, or the device's own **Schedule**) reaches every light the Channel
lists - its own Lighting Output and a Lighting Output on **another device** - and
the Channel's `Write_Status` says whether every one of those writes worked.

**[Download a prebuilt binary](https://github.com/chipkin/BACnetProfileExample-B-LS-CPP/releases)**
(Windows and Linux x64) - or build it yourself, see [Build](#build) below.

- **[TUTORIAL.md](TUTORIAL.md)** - how to extend this example and how to review
  it for conformance. Read it when you start turning this into your own device.
- **[docs/PICS.md](docs/PICS.md)** - the Protocol Implementation Conformance
  Statement: every object, every property, and who answers it.

> **Versions:** this document describes **example v1.4.0**, built and verified
> against **CAS BACnet Stack 6.4.0** (`6.x` @ `1cafa459b`), at
> **Protocol_Revision 30**, with the vendored `common/` helper at **v3.7.0**.
> Running the example prints all three - if what it prints disagrees with this
> line, trust the program and check `CHANGELOG.md`.

> **Requires a stack with the Channel and Schedule objects and WriteGroup**
> (`BACnetStack_AddChannelObject`, `BACnetStack_AddScheduleObject`,
> `BACnetStack_SendWriteGroup`, ...), **compiled with `STACK_OPTION_WRITE_GROUP`**
> (see [Build](#build)). See
> [TUTORIAL.md](TUTORIAL.md#how-the-remote-write-actually-happens) for how a
> write reaches a remote device.

## What is the B-LS (Lighting Supervisor) profile?

**B-LS (BACnet Lighting Supervisor)**, defined in Annex L.11 of ANSI/ASHRAE 135,
is the profile of a device that **commands other lights**: a lighting panel, an
area controller, a gateway in front of a lighting system. The standard defines
it by what it forwards: *"A B-LS is any device that implements Channel objects
and optionally Lighting Output and/or Binary Lighting Output objects with the
ability to forward channel writes to other BACnet devices"*.

A B-LS answers **ReadProperty** and **WriteProperty**, **executes WriteGroup**
(DS-WG-E-B, the defining BIBB) against its Channel objects, **writes to other
devices' lights** (DS-WP-A, DS-ALO-A), **executes a Schedule** (SCHED-E-B), finds
other devices and is found (DM-DDB-A/B, DM-DOB-B), accepts
**DeviceCommunicationControl** (DM-DCC-B) and accepts **TimeSynchronization**
(DM-TS-B or DM-UTC-B). It does not have to support COV, alarming or trending,
and this example implements none of them on purpose.

**But it is still a full BACnet device.** It presents the standard object
model - a **Device** object, a **Network Port** object (every device needs one),
and its own objects - and each object exposes all of its **required
properties**. The CAS BACnet Stack generates most of those automatically; this
example supplies the ones that are application-specific. The result is
conformant for **Protocol_Revision 30**. [docs/PICS.md](docs/PICS.md) lists
every property and who answers it.

More: [the B-LS profile](https://bacnetstack.com/documentation/profiles/b-ls/) on
bacnetstack.com, and [all the profiles](https://bacnetstack.com/profiles/).

## The device this example creates

```
Device 389017  "Chipkin Example B-LS"   (Vendor 389 - Chipkin Automation Systems)
    │
    ├── Analog Input 1        "Bronze"      REAL, °C; read-only; starts at 21.5
    ├── Binary Input 1        "Emerald"     active / inactive; read-only
    ├── Multi-State Input 1   "Hot Pink"    state 1..3; read-only
    ├── Analog Output 1       "Chartreuse"  REAL setpoint; commandable
    ├── Binary Output 1       "Fuchsia"     active / inactive; commandable
    ├── Multi-State Output 1  "Indigo"      state 1..3; commandable
    ├── Lighting Output 1     "Jade"        REAL 0-100 %; commandable + Lighting_Command (Channel 1's local member)
    ├── Channel 1             "Garnet"      REAL; commandable; passes every write on to Jade AND device 389016
    ├── Schedule 1            "Saffron"     writes Channel 1 at 09:00 / 17:00 daily
    ├── Calendar 1            "Cream"       readable; empty Date_List
    └── Network Port 1        "Vermilion"   the BACnet/IP port     (required on every device)
```

Device 389016 is not part of the example: it is the **other device** Channel 1
writes to. In the [Wire Tests](#wire-tests) it is simulated in Python; on a real
network it is any device with a Lighting Output 1 - for example the
[B-LD example](https://github.com/chipkin/BACnetProfileExample-B-LD-CPP), whose
default device instance is 389016, running on another host of this subnet on the
same UDP port (a BACnet/IP network is the devices sharing one UDP port, so a
device on another port never hears this one's Who-Is).

## The scenario: one WriteGroup, two lights, one of them on another device

What a B-LS is for, in one sentence: **one write to its Channel reaches every
light the Channel lists, on this device and on others.** The
[Wire Tests](#wire-tests) show it with a simulated device 389016 (a light with
Lighting Output 1) and a Python client that sends WriteGroup:

1. **The supervisor finds the other device by itself.** Channel 1 names device
   389016, so the stack's Device_Address_Binding broadcasts a Who-Is for it at
   start-up. Device 389016 answers with an I-Am, and `Device_Address_Binding`
   lists 389016.
2. **One WriteGroup reaches both lights.** The client sends WriteGroup (group 1,
   channel 1, 60.0, priority 8). Channel 1 takes the value and the stack writes it
   to Jade, locally, and sends device 389016 a WriteProperty of Lighting Output 1
   `Present_Value` = 60.0 at priority 8. Device 389016 acknowledges; `Write_Status`,
   which the stack keeps, goes IN_PROGRESS, then SUCCESSFUL (cl. 12.53.5, 12.53.7).
3. **When it fails - the other device goes offline.** The next WriteGroup still
   writes Jade. `Write_Status` stays IN_PROGRESS while the stack waits for 389016
   (a WriteProperty to Channel 1 meanwhile is refused with BUSY, cl. 12.53.5), and
   turns FAILED when the write times out (APDU_Timeout x (Number_Of_APDU_Retries +
   1): 40 s at the stack's defaults, 10 s x 4). Device 389016 comes back: the next
   WriteGroup reaches it and `Write_Status` is SUCCESSFUL again.
4. **When it fails - a light refuses the value.** Device 389016 answers the write
   with an Error, or Jade refuses 150 % (out of range): `Write_Status` is FAILED,
   and the other light is still written.

The console shows the same thing:

```
RX 21 bytes from 127.0.0.1:64935 (Network Port 1) - Unconfirmed: WriteGroup
WriteGroup: Channel 1 (Garnet) <- 60.00 @ priority 8
WriteProperty: Lighting Output 1 <- 60.00 @ priority 8
TX 26 bytes to 127.0.0.1:64934 (Network Port 1) - ConfirmedRequest: WriteProperty Lighting_Output 1.Present_Value
RX 9 bytes from 127.0.0.1:64934 (Network Port 1) - SimpleACK: WriteProperty
Remote member (device 389016, Lighting Output 1): SimpleACK
```

The console narrates the writes; `Write_Status` itself is the stack's, so read it over
BACnet (it reads IN_PROGRESS while the remote write is out, then SUCCESSFUL).

> **Every write to Channel 1 is passed on.** The stack passes a WriteProperty and
> Schedule 1's write to Channel 1's members exactly as it does a WriteGroup
> (135-2024 cl. 12.53.5), and the stack's `Write_Status` follows each of them
> (`main.cpp` section 5). Schedule 1 writes Channel 1 (100.0 at priority 12) on
> the example's first tick, before device 389016 has answered a Who-Is. Jade takes
> 100 % at once; the stack holds the write to 389016 until its I-Am binds it or
> APDU_Timeout x (Number_Of_APDU_Retries + 1) = 40 s has passed, and `Write_Status` is
> IN_PROGRESS meanwhile. A WriteProperty of Channel 1 `Present_Value` in that window
> is refused BUSY (Error Class OBJECT, cl. 12.53.5): that is the stack's behaviour.

### What is real and what is simulated

**Real BACnet behaviour** - everything the Channel, the WriteGroup, the remote
WriteProperty, `Write_Status` and the Schedule do. Jade's Lighting Output engine
(`main.cpp` section 3, the same engine as the
[B-LD example](https://github.com/chipkin/BACnetProfileExample-B-LD-CPP)) is real
BACnet too: a `fadeTo` or `rampTo` takes time, with `Tracking_Value` moving and
`In_Progress` reporting `fadeActive` / `rampActive`; the step, warn, restore and
toggle operations follow Table 12-67; `NONE` is refused.

**The lamp simulation** (not BACnet code): Jade has no lamp. A blink-warn prints
`Simulation: the lamp blinks` instead of flashing a light, and a real driver
would dim the hardware to `Tracking_Value`.

More: the [Channel and Lighting Output objects](https://bacnetstack.com/documentation/objects/),
[DS-WG-E-B](https://bacnetstack.com/documentation/bibbs/ds-wg-e-b/) and
[SCHED-E-B](https://bacnetstack.com/documentation/bibbs/sched-e-b/) on
bacnetstack.com.

## What this example supports

The example implements every BIBB the B-LS profile requires (the Annex L.11
table), and nothing beyond that.

### BIBBs (BACnet Interoperability Building Blocks)

| BIBB | Description | Supported |
|------|-------------|:---------:|
| [DS-RP-B](https://bacnetstack.com/documentation/bibbs/ds-rp-b/) | Data Sharing - ReadProperty - B | ✅ |
| [DS-WP-A](https://bacnetstack.com/documentation/bibbs/ds-wp-a/) | Data Sharing - WriteProperty - A | ✅ (the stack's WriteProperty to device 389016 when a write reaches Channel 1; `main.cpp` follows the answer through the SimpleACK / Error / Reject / Abort / Timeout hooks) |
| [DS-WP-B](https://bacnetstack.com/documentation/bibbs/ds-wp-b/) | Data Sharing - WriteProperty - B | ✅ (the outputs, Jade, Channel 1) |
| [DS-WG-E-B](https://bacnetstack.com/documentation/bibbs/ds-wg-e-b/) | Data Sharing - WriteGroup - External - B (the defining BIBB) | ✅ (Channel 1 passes the write on to Jade and device 389016; `Write_Status` follows it) |
| [DS-ALO-A](https://bacnetstack.com/documentation/bibbs/ds-alo-a/) | Data Sharing - Advanced Lighting Output - A | ✅ (the same WriteProperty as DS-WP-A, to device 389016's Lighting Output 1) |
| [SCHED-E-B](https://bacnetstack.com/documentation/bibbs/sched-e-b/) | Scheduling - External - B | ✅ (Schedule 1 writes Channel 1's `Present_Value` at priority 12; the Channel passes it on) |
| [DM-DDB-A](https://bacnetstack.com/documentation/bibbs/dm-ddb-a/) | Device Management - Dynamic Device Binding - A | ✅ (the stack's Who-Is for device 389016; also the `'d'` key) |
| [DM-DDB-B](https://bacnetstack.com/documentation/bibbs/dm-ddb-b/) | Device Management - Dynamic Device Binding - B | ✅ |
| [DM-DOB-B](https://bacnetstack.com/documentation/bibbs/dm-dob-b/) | Device Management - Dynamic Object Binding - B | ✅ |
| [DM-DCC-B](https://bacnetstack.com/documentation/bibbs/dm-dcc-b/) | Device Management - DeviceCommunicationControl - B | ✅ |
| [DM-TS-B](https://bacnetstack.com/documentation/bibbs/dm-ts-b/) / [DM-UTC-B](https://bacnetstack.com/documentation/bibbs/dm-utc-b/) | Device Management - TimeSynchronization / UTCTimeSynchronization - B (the profile needs one of them) | ✅ (both) |

**Deliberately NOT included** - a B-LS does not require them: ReadPropertyMultiple,
SubscribeCOV, alarms and events, trending, backup/restore.

### Services (executed / B-side)

| Service | Notes |
|---------|-------|
| ReadProperty | Responds to property reads (DS-RP-B). |
| WriteProperty | Commands the outputs, Jade and Channel 1, and sets their writable properties (DS-WP-B). |
| WriteGroup | Matches Channel 1 by `Control_Groups` and `Channel_Number` and passes the value on to its members (DS-WG-E-B). |
| Who-Is / I-Am | Answers Who-Is with I-Am, and broadcasts an I-Am on start-up (DM-DDB-B). |
| Who-Has / I-Have | Answers Who-Has with I-Have (DM-DOB-B). |
| DeviceCommunicationControl | Accepts an enable/disable-initiation request, checking the password set with `--dcc-password`; the stack runs the state machine (DM-DCC-B). |
| TimeSynchronization, UTCTimeSynchronization | Sets the device clock that `Local_Date`/`Local_Time` read (DM-TS-B, DM-UTC-B). |

The device also **sends** requests (A-side): the stack's WriteProperty to device
389016 (DS-WP-A, DS-ALO-A) and Who-Is (DM-DDB-A); the `'w'` and `'d'` keys send a
WriteGroup and a Who-Is of their own.
More: [acting as a client](https://bacnetstack.com/documentation/using-the-stack/acting-as-a-client/)
on bacnetstack.com.

### Object types

| Object type | Instance | Name |
|-------------|:--------:|------|
| Device | 389017 | Chipkin Example B-LS |
| Analog Input | 1 | Bronze |
| Binary Input | 1 | Emerald |
| Multi-State Input | 1 | Hot Pink |
| Analog Output | 1 | Chartreuse |
| Binary Output | 1 | Fuchsia |
| Multi-State Output | 1 | Indigo |
| Lighting Output | 1 | Jade |
| Channel | 1 | Garnet |
| Schedule | 1 | Saffron |
| Calendar | 1 | Cream |
| Network Port | 1 | Vermilion |

Three pieces work together to drive a remote write: Channel 1 ("Garnet") holds
one local and one remote object-property reference; an incoming WriteGroup
(DS-WG-E-B) matches the Channel by its `Channel_Number` / `Control_Groups` and
the stack passes the write on to every reference; Schedule 1 ("Saffron") writes
the same Channel's `Present_Value` at 09:00/17:00 daily, and a demo exception
event for today (from 00:00:05) means it is already writing 100 % when the device
starts. The remote write itself is performed by the stack, addressed through its
own Device_Address_Binding, not by application code - see
[TUTORIAL.md](TUTORIAL.md#how-the-remote-write-actually-happens).

Every required property of every object, and who answers it, is in
[docs/PICS.md](docs/PICS.md). More: [object types](https://bacnetstack.com/documentation/objects/)
on bacnetstack.com.

## Requires the CAS BACnet Stack (licensed product)

This example **builds against the CAS BACnet Stack, which is a commercial Chipkin
product** - it is not free or open source, and there is no public/trial build.
The stack is referenced here as the **private** git submodule
`submodules/cas-bacnet-stack`; you can only fetch and build it once you have a CAS
BACnet Stack license and access to that repository.

**To get the CAS BACnet Stack (and access to build this example), contact
Chipkin:** <https://store.chipkin.com/services/stacks/bacnet-stack> or
sales@chipkin.com.

You do not need a stack licence to *read* this example, or to run a
[prebuilt release binary](https://github.com/chipkin/BACnetProfileExample-B-LS-CPP/releases).
The licence is what lets you *build* it - that is the part the stack submodule
gates.

## What's in this repository

This is a **self-contained** project. It ships:

- `main.cpp` - the example device.
- `common/` - the shared helper (UDP, callbacks, CLI, keyboard) vendored in.
- `CMakeLists.txt` - the build, the same on Windows, Linux, and macOS.
- `docs/PICS.md` - the conformance statement.
- `docs/objects.json` - the input to the objects-and-properties generator.
- `TODO.md` - known gaps and what is not implemented on purpose.
- `tests/` - the [Wire Tests](#wire-tests), and `wiretest/`, the shared Python
  harness they are written against (vendored, like `common/`).
- `submodules/cas-bacnet-stack/` - the **CAS BACnet Stack as a git submodule**
  (private; requires a license - see above). Its sources are compiled into the
  executable, so there is no library or DLL to build, ship, or install.

## Prerequisites

- A C++17 compiler (MSVC, GCC, or Clang).
- CMake >= 3.15.
- Git (to fetch the stack submodule).

### Windows

- **C++ compiler** - install
  [Visual Studio Community](https://visualstudio.microsoft.com/downloads/)
  (free) and select the **"Desktop development with C++"** workload.
- **CMake** - from <https://cmake.org/download/>, or `winget install Kitware.CMake`.

### Linux / macOS

- Debian/Ubuntu: `sudo apt install build-essential cmake git`
- macOS: `xcode-select --install` and `brew install cmake`

## Build

CMake only, and the same two commands on every platform:

```bash
git clone --recursive https://github.com/chipkin/BACnetProfileExample-B-LS-CPP.git
cd BACnetProfileExample-B-LS-CPP

cmake -B build -S .
cmake --build build --config Release
```

Already cloned without `--recursive`? Run `git submodule update --init --recursive`
first - the build needs the stack submodule.

> **The first build takes a few minutes** - it compiles the entire CAS BACnet
> Stack (~600 source files) into the executable. Rebuilds after that are
> incremental and take seconds.

If your CAS BACnet Stack lives somewhere other than the bundled submodule, point
CMake at it: `cmake -B build -S . -D CAS_STACK_DIR=/path/to/cas-bacnet-stack`.

> **WriteGroup must be compiled into the stack.** Without
> `STACK_OPTION_WRITE_GROUP` the stack can neither execute nor send a WriteGroup,
> and this example stops at start-up with `Error: Failed to enable the WriteGroup
> service.` The stack's default preset (`STACK_OPTION_TARGET_FULL`) turns it on,
> and so does `STACK_OPTION_PROFILE_B_LS`; `CMakeLists.txt` also defines it for the
> default build above, which compiles the stack from source. If you link a
> prebuilt stack library instead (`-D CAS_BACNET_STACK_LINK=STATIC` or `DLL`),
> build that library with the default preset, the B-LS preset, or
> `STACK_OPTION_WRITE_GROUP` defined.

More: [Building the examples](https://bacnetstack.com/documentation/getting-started/building-the-examples/)
and [stack presets](https://bacnetstack.com/documentation/configuration/presets/)
on bacnetstack.com. This example builds with the stack's default options. For a
smaller build, the `STACK_OPTION_PROFILE_B_LS` preset turns on
DeviceCommunicationControl, time synchronization, WriteGroup and the Channel and
Schedule object types; choose the other object types this example adds (Analog,
Binary and Multi-State Input and Output, Lighting Output, Calendar, Network Port)
yourself.

## Run

```bash
# Linux / macOS
./build/BACnetExampleBLS

# Windows
.\build\Release\BACnetExampleBLS.exe
```

Expected output:

```
BACnet B-LS (Lighting Supervisor) Example - C++ v1.4.0
CAS BACnet Stack version: 6.4.0.0
Common helper (common/) version: 3.7.0
FYI: Listening for BACnet/IP on UDP port 47808 (Network Port 1).
TX 21 bytes to 192.168.3.255:47808 (broadcast) (Network Port 1) - Unconfirmed: I-Am
FYI: Device 389017 ("Chipkin Example B-LS") ready. Vendor ID 389. Press 'h' for help.
FYI: Lighting Output 1 (Jade) starts at 0.0% (off). WriteProperty its
     Lighting_Command to fade/ramp/step/warn it, or its Present_Value to set a level.
FYI: Channel 1 (Garnet) fans every write out to Jade AND remote device 389016.
     Press 'd' to discover it (Who-Is), then 'w' to fire a demo WriteGroup.
     Schedule 1 (Saffron) writes Channel 1 at 09:00/17:00 daily; a demo
     exception for today (from 00:00:05) has it writing 100% now.
RX 21 bytes from 192.168.3.64:47808 (Network Port 1) - Unconfirmed: I-Am
Write: Channel 1 (Garnet) <- 100.00 @ priority 12
WriteProperty: Lighting Output 1 Present_Value <- 100.00 @ priority 12
TX 20 bytes to 192.168.3.255:47808 (broadcast) (Network Port 1) - Unconfirmed: Who-Is DNET=65535
```

`Write:` is Schedule 1 writing Channel 1 as soon as the device starts: its demo
exception event covers today from 00:00:05, so it is already in effect. The
Channel passes it on to Jade at once; device 389016 is not known yet, so the stack
holds its write and `Write_Status` stays IN_PROGRESS (up to 40 s, then FAILED). The `Who-Is` is the stack's
Device_Address_Binding looking for device 389016. When it answers, the console
prints `I-Am: remote device 389016 is at ... - Channel 1 can write to it now.`,
and the next write to Channel 1 reaches it.

The device listens on UDP **47808** (BACnet/IP). Allow that port through your
firewall. To use a different port, pass `--port` (see below).

> **A wall of red `Error:` lines at start-up is expected and is not your bug** -
> it is the stack's own debug logging (the device hearing its own broadcast I-Am,
> and a one-time BACnet/SC UUID notice). [TUTORIAL.md](TUTORIAL.md#troubleshooting)
> explains both. More: [Troubleshooting](https://bacnetstack.com/documentation/getting-started/troubleshooting/)
> and [debug logging](https://bacnetstack.com/documentation/using-the-stack/debug-logging/)
> on bacnetstack.com.

### Command-line options

| Option | Default | Meaning |
|--------|---------|---------|
| `--port <n>` | `47808` | UDP port to listen on (BACnet/IP). |
| `--deviceID <n>` | `389017` | The device's BACnet instance number (BACnet requires this to be configurable). |
| `--deviceName <text>` | `Chipkin Example B-LS` | The Device object's `Object_Name`, 1..255 bytes, no control characters. It must be unique across the BACnet internetwork, so give every unit its own (BACnet requires it to be configurable, like the instance). An invalid value prints a warning and keeps the default. |
| `--dcc-password <string>` | none | Require this password on DeviceCommunicationControl. Prints a `FYI: ... requires a password` line at start-up (never the password). |
| `--xml` | off | Print every received and sent BACnet message as an indented XML block instead of a one-line summary (very verbose; for protocol debugging). |
| `--help`, `-h` | - | Show usage and exit. |
| `--version` | - | Print the example, stack, and `common/` helper versions, then exit. |

### Interactive commands

While the example runs, these keys are available:

| Key | Action |
|-----|--------|
| `h` | Show the version information and this command list. |
| `q` | Quit. |
| up arrow | Increase Analog Input 1 (`Bronze`) by 1.1. |
| down arrow | Decrease Analog Input 1 (`Bronze`) by 1.1. |
| `w` | Send a WriteGroup for Channel 1's control group (`SendWriteGroup`), alternating 100 % and 0 %. |
| `d` | Send a Who-Is so the stack can find device 389016 (`SendWhoIs`). |

The up/down keys change the live `Present_Value` of the analog input, so a
client re-reading it sees the new value. The Schedule's demo exception event
(see [Verify](#verify)) is in effect from start-up and needs no key press; `'s'`
does nothing in this example.

> **Windows reads keys from the console only.** The keys work when you type them
> in the example's own console window; they cannot be fed through a pipe.

## Verify

Use a BACnet client such as the
[**CAS BACnet Explorer**](https://store.chipkin.com/products/tools/cas-bacnet-explorer),
and optionally a device 389016 with a Lighting Output 1 on the same subnet and
UDP port (`REMOTE_DEVICE_INSTANCE` in `main.cpp`; see
[The device this example creates](#the-device-this-example-creates)):

1. **Discover** - send a **Who-Is**. The device replies with **I-Am** from
   instance **389017** (vendor **389**). It also broadcasts an I-Am at start-up.
2. **Browse the object model** - the device shows twelve objects, including
   Channel 1 (`Garnet`), Schedule 1 (`Saffron`), and Calendar 1 (`Cream`).
   Reading the Device's `Object_List` returns all twelve.
3. **Read Channel 1** - `Channel_Number` / `Control_Groups` return `1` / `[1]`;
   `List_Of_Object_Property_References` returns two entries, one local
   (Lighting Output 1) and one remote (device 389016's Lighting Output 1);
   `Write_Status` reads `in-progress` after Schedule 1's start-up write (device 389016
   was not known yet) until it binds or 40 s have passed, then `failed` until the next
   write that reaches both members.
4. **Write** - a WriteProperty to any writable object (e.g. Analog Output 1's
   `Present_Value`) is accepted; a WriteProperty to a read-only sensor (e.g.
   Analog Input 1) is rejected.
5. **WriteGroup** - send WriteGroup group 1, channel 1, a REAL level (or press
   `'w'` in the example's console): Jade takes the level, device 389016 receives a
   WriteProperty of its Lighting Output 1 at the same priority, and Channel 1's
   `Write_Status` reads `successful` - or `failed` when 389016 is not there (after
   APDU_Timeout x (Number_Of_APDU_Retries + 1), 40 s at the stack's defaults, once
   it has been found; at once if it never answered a Who-Is).
6. **Schedule** - at start-up the console logs Schedule 1 writing Channel 1
   (`Write: Channel 1 (Garnet) <- 100.00 @ priority 12`): the demo exception event
   covers today from 00:00:05. Jade takes 100 % at priority 12; see the note in
   [the scenario](#the-scenario-one-writegroup-two-lights-one-of-them-on-another-device).
7. A service not in the support table (e.g. SubscribeCOV) is **rejected**.

For the full property-by-property review, the conformance statement, and this
example's known gaps, see [TUTORIAL.md](TUTORIAL.md).

## Wire Tests

The **Wire Tests** are the checks above, automated: Python scripts that start the
example and act as a BACnet client - and, for the Channel, as device 389016 -
talking to it over BACnet/IP (UDP) from outside, as a real controller would.
Python 3 standard library only.

| Script | What it proves |
|---|---|
| `channel_fanout_test.py` | **What a B-LS is for, and when it fails**, as in [the scenario](#the-scenario-one-writegroup-two-lights-one-of-them-on-another-device): a simulated device 389016 (it hears the example's broadcasts on Linux and macOS; on Windows it announces itself with an I-Am instead), and a Python client sending the WriteGroups and WriteProperty requests. 30 counted checks on Linux (29 on Windows, which cannot hear a broadcast). |
| `fade_test.py`, `ramp_step_test.py`, `stop_priority_test.py`, `warn_test.py`, `refusal_test.py` | Jade's `Lighting_Command` operations, refusals and timing (the B-LD example's Lighting Output tests; see [tests/README.md](tests/README.md)). |
| `discovery_test.py` | What a client such as Explorer does when it discovers a device: Who-Is, the Device's `Object_List`, then every object's `Property_List` and a ReadProperty of every property it lists. Every read must come back as a value. |
| `configuration_test.py` | The command line: `--deviceID` and `--deviceName` set the Device's instance and Object_Name at start-up (Who-Is, ReadProperty and Who-Has see them; a write of the name is refused), invalid names keep the default, and `--help` lists exactly the options the example reads. |
| `dcc_test.py` | DeviceCommunicationControl with `--dcc-password`: a wrong or missing password is refused with PASSWORD_FAILURE, the right one accepted; disable-initiation keeps the device answering, enable restores it; with no `--dcc-password`, no password is required. |

Run them all:

```bash
python3 tests/run_wire_tests.py --exe build/BACnetExampleBLS          # Linux/macOS
python tests\run_wire_tests.py --exe build\Release\BACnetExampleBLS.exe   # Windows
```

It ends with `ALL WIRE TESTS PASSED` (exit 0) in about a minute and a half (the offline
member's write has to time out). CI runs it on Linux after the smoke test.
[tests/README.md](tests/README.md) says what each check proves and how each was
shown to fail without the feature it checks.

## The BACnet profile example series

<!-- PROFILE-TABLE:BEGIN (the same table is in every example repository: change them all together) -->
There is one example repository per standardized device profile in ASHRAE 135-2024 Annex L. An example marked ⛔ is blocked: the stack cannot yet perform that profile's function through its public API, and the example's README says what it does today. Pick the profile your device claims, then the language you build in. "Ask" means the example hasn't been built yet for that language - [contact Chipkin](https://store.chipkin.com/contact-us) if you need one.

### Controllers (Annex L.4)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-SS**](https://bacnetstack.com/documentation/profiles/b-ss/) Smart Sensor | [B-SS-CPP](https://github.com/chipkin/BACnetProfileExample-B-SS-CPP) | [B-SS-Node](https://github.com/chipkin/BACnetProfileExample-B-SS-Node) | [B-SS-CS](https://github.com/chipkin/BACnetProfileExample-B-SS-CS) | [B-SS-Rust](https://github.com/chipkin/BACnetProfileExample-B-SS-Rust) | [B-SS-Python](https://github.com/chipkin/BACnetProfileExample-B-SS-Python) | [B-SS-Go](https://github.com/chipkin/BACnetProfileExample-B-SS-Go) |
| [**B-SA**](https://bacnetstack.com/documentation/profiles/b-sa/) Smart Actuator | [B-SA-CPP](https://github.com/chipkin/BACnetProfileExample-B-SA-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ASC**](https://bacnetstack.com/documentation/profiles/b-asc/) Application Specific Controller | [B-ASC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ASC-CPP) | [B-ASC-Node](https://github.com/chipkin/BACnetProfileExample-B-ASC-Node) | [B-ASC-CS](https://github.com/chipkin/BACnetProfileExample-B-ASC-CS) | Ask | [B-ASC-Python](https://github.com/chipkin/BACnetProfileExample-B-ASC-Python) | Ask |
| [**B-AAC**](https://bacnetstack.com/documentation/profiles/b-aac/) Advanced Application Controller | [B-AAC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AAC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-BC**](https://bacnetstack.com/documentation/profiles/b-bc/) Building Controller | [B-BC-CPP](https://github.com/chipkin/BACnetProfileExample-B-BC-CPP) | Ask | [B-BC-CS](https://github.com/chipkin/BACnetProfileExample-B-BC-CS) | Ask | [B-BC-Python](https://github.com/chipkin/BACnetProfileExample-B-BC-Python) | Ask |

### Life safety controllers (Annex L.5)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-LSC**](https://bacnetstack.com/documentation/profiles/b-lsc/) Life Safety Controller | [B-LSC-CPP](https://github.com/chipkin/BACnetProfileExample-B-LSC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ALSC**](https://bacnetstack.com/documentation/profiles/b-alsc/) Advanced Life Safety Controller | [B-ALSC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ALSC-CPP) | Ask | Ask | Ask | Ask | Ask |

### Access control controllers (Annex L.6)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-ACC**](https://bacnetstack.com/documentation/profiles/b-acc/) Access Control Controller | [B-ACC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACC-CPP) ⛔ blocked on stack #2150, #2044 | Ask | Ask | Ask | Ask | Ask |
| [**B-AACC**](https://bacnetstack.com/documentation/profiles/b-aacc/) Advanced Access Control Controller | [B-AACC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AACC-CPP) ⛔ blocked on stack #2150, #2044 | Ask | Ask | Ask | Ask | Ask |

### Lighting controllers (Annex L.11)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-LD**](https://bacnetstack.com/documentation/profiles/b-ld/) Lighting Device | [B-LD-CPP](https://github.com/chipkin/BACnetProfileExample-B-LD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-LS**](https://bacnetstack.com/documentation/profiles/b-ls/) Lighting Supervisor | [B-LS-CPP](https://github.com/chipkin/BACnetProfileExample-B-LS-CPP) | Ask | Ask | Ask | Ask | Ask |

### Elevator controllers (Annex L.13)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-EM**](https://bacnetstack.com/documentation/profiles/b-em/) Elevator Monitor | [B-EM-CPP](https://github.com/chipkin/BACnetProfileExample-B-EM-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-EC**](https://bacnetstack.com/documentation/profiles/b-ec/) Elevator Controller | [B-EC-CPP](https://github.com/chipkin/BACnetProfileExample-B-EC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-AEC**](https://bacnetstack.com/documentation/profiles/b-aec/) Advanced Elevator Controller | [B-AEC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AEC-CPP) | Ask | Ask | Ask | Ask | Ask |

### Authentication and authorization (Annex L.14)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-AS**](https://bacnetstack.com/documentation/profiles/b-as/) Authorization Server | [B-AS-CPP](https://github.com/chipkin/BACnetProfileExample-B-AS-CPP) ⛔ blocked on stack #2043 | Ask | Ask | Ask | Ask | Ask |

### Miscellaneous (Annex L.7, combinable with any one family)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-BBMD**](https://bacnetstack.com/documentation/profiles/b-bbmd/) Broadcast Management Device | [B-BBMD-CPP](https://github.com/chipkin/BACnetProfileExample-B-BBMD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ACDC**](https://bacnetstack.com/documentation/profiles/b-acdc/) Access Control Door Controller | [B-ACDC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACDC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ACCR**](https://bacnetstack.com/documentation/profiles/b-accr/) Access Control Credential Reader | [B-ACCR-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACCR-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-RTR**](https://bacnetstack.com/documentation/profiles/b-rtr/) Router | [B-RTR-CPP](https://github.com/chipkin/BACnetProfileExample-B-RTR-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-GW**](https://bacnetstack.com/documentation/profiles/b-gw/) Gateway | [B-GW-CPP](https://github.com/chipkin/BACnetProfileExample-B-GW-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-DAP**](https://bacnetstack.com/documentation/profiles/b-dap/) Device Address Proxy | [B-DAP-CPP](https://github.com/chipkin/BACnetProfileExample-B-DAP-CPP) ⛔ blocked on stack #2032 | Ask | Ask | Ask | Ask | Ask |
| [**B-SCHUB**](https://bacnetstack.com/documentation/profiles/b-schub/) BACnet/SC Hub | [B-SCHUB-CPP](https://github.com/chipkin/BACnetProfileExample-B-SCHUB-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-GENERAL**](https://bacnetstack.com/documentation/profiles/b-general/) General device (Annex L.8) | *(satisfied by every example above)* | — | — | — | — | — |

### Operator interfaces and workstations (Annex L.1–L.3, L.9–L.10, L.12)

Client-side profiles.

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-OD**](https://bacnetstack.com/documentation/profiles/b-od/) Operator Display | [B-OD-CPP](https://github.com/chipkin/BACnetProfileExample-B-OD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-OWS**](https://bacnetstack.com/documentation/profiles/b-ows/) Operator Workstation | planned | — | — | — | — | — |
| [**B-AWS**](https://bacnetstack.com/documentation/profiles/b-aws/) Advanced Operator Workstation | planned | — | — | — | — | — |
| [**B-XAWS**](https://bacnetstack.com/documentation/profiles/b-xaws/) Extended Advanced Operator Workstation | planned | — | — | — | — | — |
| [**B-LSAP**](https://bacnetstack.com/documentation/profiles/b-lsap/) Life Safety Annunciator Panel | planned | — | — | — | — | — |
| [**B-LSWS**](https://bacnetstack.com/documentation/profiles/b-lsws/) Life Safety Workstation | planned | — | — | — | — | — |
| [**B-ALSWS**](https://bacnetstack.com/documentation/profiles/b-alsws/) Advanced Life Safety Workstation | planned | — | — | — | — | — |
| [**B-ACSD**](https://bacnetstack.com/documentation/profiles/b-acsd/) Access Control Security Display | planned | — | — | — | — | — |
| [**B-ACWS**](https://bacnetstack.com/documentation/profiles/b-acws/) Access Control Workstation | planned | — | — | — | — | — |
| [**B-AACWS**](https://bacnetstack.com/documentation/profiles/b-aacws/) Advanced Access Control Workstation | planned | — | — | — | — | — |
| [**B-LOD**](https://bacnetstack.com/documentation/profiles/b-lod/) Lighting Operator Display | planned | — | — | — | — | — |
| [**B-ALWS**](https://bacnetstack.com/documentation/profiles/b-alws/) Advanced Lighting Workstation | planned | — | — | — | — | — |
| [**B-LCS**](https://bacnetstack.com/documentation/profiles/b-lcs/) Lighting Control Station | planned | — | — | — | — | — |
| [**B-ALCS**](https://bacnetstack.com/documentation/profiles/b-alcs/) Advanced Lighting Control Station | planned | — | — | — | — | — |
| [**B-ED**](https://bacnetstack.com/documentation/profiles/b-ed/) Elevator Display | planned | — | — | — | — | — |
| [**B-EWS**](https://bacnetstack.com/documentation/profiles/b-ews/) Elevator Workstation | planned | — | — | — | — | — |
| [**B-AEWS**](https://bacnetstack.com/documentation/profiles/b-aews/) Advanced Elevator Workstation | planned | — | — | — | — | — |

⛔ = Blocked Example (blocked on the named stack gap). "Ask" = not yet built for that language; contact Chipkin if you need it. Profile definitions: ANSI/ASHRAE 135-2024 Annex L, and each profile's page on <https://bacnetstack.com/profiles/>. BIBB definitions: Annex K. Get the stack: <https://store.chipkin.com/services/stacks/bacnet-stack>.
<!-- PROFILE-TABLE:END -->

## References

- **ANSI/ASHRAE Standard 135** (BACnet) - the protocol standard. Object model
  (Clause 12), services (Clause 15), BACnet/IP (Annex J), device profiles
  (Annex L). Purchase / preview via the [ASHRAE store](https://www.ashrae.org/technical-resources/standards-and-guidelines).
- **What is BACnet?** - the BACnet primer:
  <https://bacnetstack.com/documentation/getting-started/bacnet-primer/>.
- **CAS BACnet Stack documentation** - <https://bacnetstack.com/documentation/>.
- **CAS BACnet Stack** - product page:
  <https://store.chipkin.com/services/stacks/bacnet-stack>.
- **CAS BACnet Explorer** - client for testing this device:
  <https://store.chipkin.com/products/tools/cas-bacnet-explorer>.
- **Shared helper used by this example** - [`common/README.md`](common/README.md).

See also [TUTORIAL.md](TUTORIAL.md), [docs/PICS.md](docs/PICS.md),
[CHANGELOG.md](CHANGELOG.md) and [TODO.md](TODO.md) (known gaps).

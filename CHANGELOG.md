# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.5.2] - 2026-XX-XX

**Notes**

-

**Added**

- (SimpleBLE) Added `set_advertised_service_data()` to local peripherals across C++, C, and all language bindings.
- (SimpleDroidBLE) Added `onSubscribed` overloads to `notify()` and `indicate()`.
- (SimpleKtBLE) Added `onSubscribed` overloads to `notify()` and `indicate()`.

**Changed**

-

**Fixed**

- (SimpleBLE) Fixed scan response service data shadowed by advertised service UUIDs on Windows and Dongl.

**Removed**

-


## [1.5.1] - 2026-12-10

**Changed**

- (SimpleBLE) Updated `LICENSE.md` to the latest NCSL-1.0 text.


## [1.5.0] - 2026-12-10

**Notes**

- **Important: SimpleBLE is now licensed under the Noncommercial Source License 1.0 (NCSL-1.0).** Please review the updated terms in `LICENSE.md`. Previously released versions (`v0.9.0` through `v1.4.0`) remain under BUSL-1.1.

**Changed**

- (SimpleBLE) Migrated the project license from BUSL-1.1 to NCSL-1.0 and updated license metadata across pkg-config and language bindings.
- (SimpleSharpBLE) Improved the NuGet package listing with fuller tags, description, icon, and release notes link.

**Fixed**

- (SimplePyBLE) Fixed Linux header inclusion in source distributions.
- (SimplePyBLE) Fixed Windows wheel builds on Python 3.11+ by targeting Windows SDK `10.0.22621.0`.


## [1.4.0] - 2026-11-03

**Notes**

- (Dongl) Dongl firmware 0.2.0 needs SimpleBLE 1.4.0 or later.

**Added**

- (SimpleDelphiBLE) Added a Lazarus runtime package.
- (SimpleDelphiBLE) Added `Async` versions of the blocking calls.
- (SimpleBLE) Added `SHA256SUMS` to releases.
- (Linux) Added pairing callbacks and the `interactive_pairing` setting to C++ and the bindings.

**Changed**

- (SimpleCBLE) The shared library includes SimpleBLE.
- (SimpleSharpBLE) Android apps load `simplecble` instead of `simpleble`.
- (SimpleDelphiBLE) The native library loads on first use.
- (Dongl) Repeated scan calls need Dongl firmware 0.2.0. Older firmware logs a warning.
- (Dongl) Opening a Dongl no longer waits an extra 100 ms.
- (Dongl) Bonded peripherals no longer report their address as `identifier()`.
- (Dongl) Subscriptions end on disconnect.
- (MacOS/iOS) `read()` no longer waits for a notification.
- (Linux) Pairing that needs a passkey or numeric comparison fails unless a pairing callback answers it.
- (SimpleDroidBLE) `notify()` and `indicate()` no longer fail when a collector falls behind.

**Fixed**

- (Dongl) Fixed a failed write to an unplugged Dongl on Linux leaving its peripherals connected.
- (Dongl) Fixed write requests failing when the peripheral takes more than a second to answer.
- (Dongl) Fixed `scan_start()` and `scan_stop()` reporting success when the Dongl fails.
- (Dongl) Fixed `disconnect()` throwing when the disconnection takes more than half a second.
- (Dongl) Fixed scan results and peripheral lookups racing with events from the Dongl.
- (Dongl) Fixed `power_off()` not showing in `bluetooth_enabled()` or the power callbacks.
- (Dongl) Fixed service UUIDs and service data past the 4th entry being dropped, with firmware 0.2.0.
- (Android) Fixed subscriptions leaking across reconnects.
- (Android) Fixed a local peripheral client's disconnect dropping notifications queued for other clients.
- (Android) Fixed scan results racing with scan events.
- (MacOS/iOS) Fixed `read()` not failing on disconnect.
- (MacOS/iOS) Fixed a descriptor `write()` to the CCCD raising an Objective-C exception.
- (Windows) Fixed local peripheral `set_value()` blocking for up to 10 s.
- (Windows) Fixed `connect()` failing for several seconds after `disconnect()`.
- (Windows) Fixed `is_connected()` and other getters waiting for running calls to finish.
- (Windows) Fixed scan results and peripheral lookups racing with scan events.
- (Linux) Fixed `Config::SimpleBluez::use_system_bus` being ignored.
- (Linux) Fixed GATT calls failing after reconnecting to a peripheral with a Battery Service.
- (Linux) Fixed BlueZ failures and D-Bus timeouts being reported as unclassified errors.
- (Linux) Fixed a descriptor `write()` to the CCCD not throwing `OperationNotSupported`.
- (Linux) Fixed `get_adapters()` throwing instead of listing Dongls when BlueZ is unavailable.
- (SimpleGoBLE) Fixed a panic in a local read handler crashing the program.
- (SimpleDroidBLE) Fixed event flows dropping events when collected slowly.


## [1.3.0] - 2026-10-27

**Added**

- (SimpleBLE) Added experimental Simulator backend.
- (SimpleBLE) Added the `AdapterInUse` exception and `ADAPTER_IN_USE` error code.
- (SimpleBLE) Added direct access to the native, Dongl and Simulator backends.
- (SimpleBLE) Added manufacturer data and non-connectable advertising to local peripherals.
- (SimpleCBLE) Added identity functions.
- (Dongl) Added `secure_connection()` to C++ and the bindings to pair with LE Secure Connections from the host.
- (SimpleGoBLE) Added Go bindings.
- (SimpleJSBLE) Added Node.js bindings.
- (SimpleRnBLE) Added React Native bindings.
- (SimpleKtBLE) Added Kotlin Multiplatform bindings.
- (SimpleSwiftBLE) Added Swift bindings.
- (SimpleDartBLE) Added Dart bindings.
- (SimpleFltBLE) Added Flutter bindings.
- (SimpleDelphiBLE) Added Delphi and Free Pascal bindings.
- (SimplePyBLE) Added local peripheral hosting and Dongl pairing callbacks.
- (SimplePyBLE) Added `SimpleBLEError` and one subclass per error, carrying the error code.
- (SimpleRsBLE) Added error codes to `Error`.
- (SimpleRsBLE) Added local peripheral hosting, configuration, backend enumeration and Dongl pairing callbacks.
- (SimpleJavaBLE) Added local peripheral hosting, configuration, backend enumeration and Dongl pairing callbacks.
- (SimpleJavaBLE) Added adapter power and connected peripherals.
- (SimpleJavaBLE) Added `SimpleJavaBleException` and one subclass per error, carrying the error code.

**Changed**

- **API CHANGE**: (SimpleCBLE) Replaced count and get-by-index calls with lists that are read once and released by the caller.
- **API CHANGE**: (SimpleRsBLE) `scan_for()` takes a `Duration`.
- **API CHANGE**: (SimpleRsBLE) Event streams yield events instead of `Result`s.
- **API CHANGE**: (SimpleJavaBLE) `scanForAsync()` returns `CompletableFuture<Void>`.
- (SimpleBLE) Advertising data reflects the latest advertisement and scan response.
- (SimpleBLE) `scan_for()` throws `InvalidArgument` exception for a negative duration.
- (SimpleBLE) Declared the BUSL-1.1 license in pkg-config files.
- (SimpleBLE) macOS 15.0 is the minimum supported version.
- (Dongl) Listing adapters no longer opens Dongls. Each Dongl opens on its first operation.
- (Dongl) The Dongl backend is enabled by default.
- (SimplePyBLE) Declared the BUSL-1.1 license in package metadata.
- (SimpleAIBLE) Declared the BUSL-1.1 license in package metadata and included the license file.
- (SimpleRsBLE) Included the license file in the crate.

**Fixed**

- (SimpleBLE) Fixed the macOS, iOS and Linux advanced functions missing from builds without their native backend.
- (Android) Fixed MTU negotiation and payload size reporting.
- (Android) Fixed compilation with NDK 30 by updating vendored fmt.
- (Android) Fixed paired peripherals not sharing callbacks with the same scanned device.
- (Android) Fixed `is_connectable()` returning an undefined value for paired peripherals that were never scanned.
- (Linux) Fixed scans missing devices that don't advertise as discoverable, like most beacons.
- (Windows) Fixed local peripheral notifications failing after a client write.
- (Windows) Fixed x86 BLE clients failing when radio management is unavailable.
- (MacOS) Fixed exceptions thrown by disconnection and notification callbacks crashing the program.
- (Dongl) Fixed C and C# adapter lists breaking with several Dongls plugged in.
- (Dongl) Fixed another program opening a Dongl's port on macOS and Linux silently breaking its adapter.
- (Dongl) Fixed a Dongl held by another process breaking the whole adapter list.
- (Dongl) Fixed every command taking up to several seconds on Windows.
- (Dongl) Fixed an unplugged Dongl leaving its peripherals connected and commands waiting for a timeout.
- (Dongl) Fixed Bluetooth being reported as enabled without a Dongl plugged in.
- (Dongl) Fixed timeouts, serial port failures and missing attributes being reported as unclassified errors.
- (SimpleSharpBLE) Fixed iOS and Mac Catalyst minimum versions.
- (SimpleSharpBLE) Fixed lists repeating or missing entries, or failing with "index is out of range", during a scan.
- (SimpleJavaBLE) Fixed several Dongls appearing as one adapter.
- (SimpleJavaBLE) Fixed adapter listeners stopping after adapters were enumerated again.
- (SimpleJavaBLE) Fixed races between scan callbacks and other calls.
- (SimpleJavaBLE) Fixed programs aborting at exit on macOS.
- (SimpleJavaBLE) Fixed building with GCC 15.
- (SimpleJavaBLE) Fixed loading on macOS in Java runtimes without the `java.desktop` module.
- (SimpleJavaBLE) Fixed programs not exiting after `main` returned.
- (SimpleJavaBLE) Fixed programs hanging at exit while callbacks were running.
- (SimpleJavaBLE) Fixed `Async` calls blocking the common pool.
- (SimplePyBLE) Fixed GIL deadlocks when replacing or clearing callbacks.
- (SimplePyBLE) Fixed `asyncio` deprecation warnings on Python 3.14.
- (SimplePyBLE) Fixed `aio` programs crashing at exit on macOS when Bluetooth access isn't granted.
- (SimplePyBLE) Fixed programs aborting at exit while a callback or subscription was still registered.
- (SimplePyBLE) Fixed replaced callbacks staying alive until their adapter or peripheral object was deleted.
- (SimplePyBLE) Fixed adapter and peripheral calls freezing other threads, and timing out on a Dongl while callbacks ran.
- (SimplePyBLE) Fixed exceptions raised by `async def` callbacks in `aio` being silently dropped.
- (SimpleRsBLE) Fixed linking on macOS and in Windows debug builds.
- (SimpleRsBLE) Fixed a use-after-free on notifications for dropped peripherals.
- (SimpleRsBLE) Fixed creating or dropping a handle silencing other handles' events.
- (SimpleRsBLE) Fixed blocking calls freezing other clones of the same handle.
- (SimpleRsBLE) Fixed event streams dropping events when read slowly.
- (SimpleRsBLE) Fixed `notify()` and `indicate()` missing the first values.

**Removed**

- (SimpleJavaBLE) Removed the demo `Main` class from the JAR.


## [1.2.0] - 2026-09-28

**Notes**

- (SimpleCBLE) The C API is undergoing a major refactor with breaking changes to function signatures, error handling, and callback registration.

**Added**

- (Dongl) Added pairing and bonded-peripheral management with typed passkey callbacks.
- (Dongl) Added service data, descriptor I/O, and negotiated MTU reporting.
- (Linux) Added Dongl backend support.
- (SimpleBluez) Added device connection-state change callbacks.
- (Linux) Added local peripheral-mode support.
- (MacOS) Added local peripheral-mode support.
- (Windows) Added local peripheral-mode support.
- (Android) Added local peripheral-mode support.
- (SimpleDroidBLE) Added Kotlin local peripheral, service, characteristic, advertising, permission, and event APIs.
- (SimpleBLE) Added initial local peripheral-mode API scaffolding.
- (SimpleBLE) Added error codes and conversion from exceptions to owned error objects.
- (SimpleBLE) Exposed backend availability definitions to CMake consumers.
- (SimpleCBLE) Added backend enumeration, identifiers, Bluetooth status, and per-backend adapter access.
- (SimpleCBLE) Added local peripheral hosting with GATT services, characteristics, and callbacks.
- (SimpleCBLE) Added Dongl pairing callbacks and platform-specific advanced APIs.
- (SimpleSharpBLE) Added .NET 10 bindings and NuGet packaging for Windows, Linux, Android, macOS, iOS/iPadOS, and Mac Catalyst.

**Changed**

- **API CHANGE**: (SimpleCBLE) Replaced status returns with direct results and reusable error objects exposing codes and messages.
- **API CHANGE**: (SimpleCBLE) Replaced fixed-size payload and GATT arrays with allocated data and explicit release functions.
- **API CHANGE**: (SimpleBLE) Replaced `Local::Advertisement` with additive advertised-service APIs on local peripherals.
- **API CHANGE**: (SimpleDroidBLE) Replaced `LocalAdvertisement` with additive advertised-service APIs on local peripherals.
- (Dongl) Consolidated UUID conversion and routed diagnostics through SimpleBLE logging.
- (Dongl) `connect()` waits for the Dongl's result instead of retrying. Requires Dongl firmware 0.1.0.
- (Dongl) Advertising data reflects the latest advertisement and scan response.
- (SimpleBLE) Scan methods check Bluetooth on the adapter's own backend.
- (MacOS) CoreBluetooth starts on first use.
- (SimpleBluez) `DiscoveryFilter::DuplicateData` defaults to `false`, matching BlueZ's behavior.

**Fixed**

- (Dongl) Fixed scan callbacks, advertising-data merging, and disconnect notifications.
- (Dongl) Fixed queued pairing callbacks running after unregistration.
- (Dongl) Fixed UUIDs reported in uppercase.
- (Dongl) Fixed truncated reads of long values.
- (Dongl) Fixed a late response being returned for the next command.
- (Dongl) Fixed data races on advertising data during scans.
- (SimpleBLE/SimpleCBLE) Corrected advanced API build guards for non-Apple platforms.
- (SimpleJavaBLE) Fixed JPMS compatibility with a stable automatic module name.
- (SimpleCBLE) Fixed out-of-bounds reads when copying short service, characteristic, and descriptor UUIDs.
- (SimpleCBLE) Fixed installed headers, CMake package configuration, and shared-library dependency lookup.
- (Windows) Fixed `is_connectable()` not updating after the first advertisement.
- (Linux) Fixed `rssi()` and `tx_power()` returning 0 instead of -32768 when never received.
- (Android) Fixed `tx_power()` reading the extended advertising header instead of the TX Power Level field.
- (SimpleBluez) Fixed discovery filters not sending `DuplicateData` when it is enabled.
- (Windows) Fixed scan responses clearing `tx_power()` and `manufacturer_data()` from the advertisement.

**Removed**

-


## [1.1.0] - 2026-08-09

**Notes**

- The deprecated legacy BlueZ backend has been removed. Linux now exclusively uses SimpleBluez; applications should remove any C++ or C backend-selection configuration.

**Added**

- (Android) Added support for scanning extended advertisements.
- (MacOS/iOS) Added advanced retrieval of cached CoreBluetooth peripherals by UUID.
- (Python) Completed configuration bindings and exposed backend enumeration and advanced cached CoreBluetooth peripheral retrieval.
- (SimpleDroidBLE) Added permission helpers, paired peripherals, write operations, and descriptor access.
- (SimpleDroidBLE) Added the SimpleBLE Explorer example.
- (SimpleDroidBLE) Published SimpleDroidBLE and SimpleDroidBridge on Maven Central with native libraries for all four supported Android ABIs.
- (SimpleJavaBLE) Published SimpleJavaBLE on Maven Central with bundled native libraries for Windows, macOS, and Linux.
- (Windows) Added support for scanning extended advertisements.

**Changed**

- (Python) Delegated runtime log filtering to the standard `logging` module without exposing native logging controls.
- (SimpleJNI) Shared Java collection wrappers across JNI bindings.
- (SimpleDroidBLE) Replaced manual JNI plumbing with SimpleJNI.
- **API CHANGE**: (SimpleDroidBLE) Strongly typed Bluetooth addresses and discovered GATT UUIDs.
- **API CHANGE**: (SimpleDroidBLE) Exposed callbacks as read-only flows and notification streams as cancellation-aware `Flow`s.
- **API CHANGE**: (SimpleDroidBLE) Made blocking GATT operations main-safe suspending calls.
- (Windows) Ignored synthetic WinRT out-of-range scan events.

**Fixed**

- (Android) Fixed oversized write commands being silently truncated.
- (MacOS) Fixed peripheral identifiers to prefer advertised local names over cached GAP names.
- (Python) Corrected async callback type hints and modernized annotations. **(Thanks, josmithua!)**
- (Python) Released the GIL while disconnecting so concurrent blocking disconnects can overlap.
- (SimpleBluez) Fixed discovery filters dropping non-string values.
- (SimpleBluez) Fixed UUID lookups returning invalid service and characteristic proxies.
- (SimpleDroidBLE) Fixed coroutine dependency exposure and silent notification buffer overflows.
- (SimpleDroidBLE) Fixed JNI error propagation, byte-array conversion, and callback cleanup.
- (Linux/Windows) Fixed notification callbacks remaining retained after unsubscribe.
- (Windows) Fixed restricted GATT services preventing discovery of subsequent services.
- (SimpleJavaBLE) Fixed notification callbacks being garbage-collected while subscriptions are active.
- (SimpleJavaBLE) Fixed JVM crashes while translating Java callback exceptions.

**Removed**

- **API CHANGE**: (Linux/SimpleCBLE) Removed the legacy BlueZ backend and the C++ and C configuration APIs that selected it.


## [1.0.0] - 2026-07-15

**Added**

- (SimpleAIBLE) Added a `simpleaible` command with `install` and `uninstall` subcommands for the agent skill.
- (SimpleBluez) Added support for setting LE advertisement secondary channels, including `2M`, and querying supported secondary channels.
- (SimpleBluez) Added fd-backed `AcquireNotify` callbacks for local GATT characteristics.
- (SimpleBluez) Added runtime control for the optional `NotifyAcquired` property on local GATT characteristics.
- (SimpleBluez) Added callback registration for adapter `Powered` property changes.
- (SimpleCBLE) Added C API accessors for SimpleBLE configuration options.
- (SimpleDBus) Added a Unix socket RAII primitive for D-Bus APIs that exchange file descriptors.
- (SimpleDBus) Added support for invalidating optional exported properties.
- (SimpleDBus) Formalized `org.freedesktop.DBus.Introspectable` as a dedicated interface for exported proxy objects.
- (Linux) Added adapter power callbacks for BlueZ `Powered` changes.
- (MacOS) Added adapter power callbacks for CoreBluetooth state changes.
- (Python) Forwarded SimpleBLE logs to Python's `logging` module under the `simplepyble` logger.
- (Windows) Added support for `Peripheral::is_paired`.

**Changed**

- (SimpleAIBLE) Bundled the agent skill into the Python package.
- **API CHANGE**: (SimpleBluez) Updated `ReadValue` and `WriteValue` callbacks to expose BlueZ server-side options.
- (SimpleBluez) Preloaded the D-Bus `Properties` interface on Device proxies to support refreshed BlueZ device properties.
- (Linux) Switched the default BlueZ implementation from legacy to SimpleBluez.
- (Linux) Start the BlueZ dispatch loop before registering the pairing agent.
- (Windows) Build the SimpleBLE target as C++20 when using MSVC, and require Windows SDK 10.0.22621.0 or newer for compatible C++/WinRT coroutine headers.
- (Windows) Deprecated `SimpleBLE::Config::WinRT::experimental_use_own_mta_apartment`; SimpleBLE now uses its own WinRT MTA apartment by default and the flag remains only for compatibility.

**Fixed**

- (Android) Fixed GATT read, write, service discovery and MTU-change callbacks to honor the reported GATT status instead of always reporting success.
- (Android) Fixed stale service discovery state not being reset on disconnect, which broke reconnection.
- (Linux) Fixed connection state reporting to wait for locally-dispatched service resolution.
- (Linux) Fixed connection timeouts when services were already locally resolved.
- (Linux) Fixed `Adapter::power_on` and `Adapter::power_off`.
- (Linux) Fixed BlueZ backend selection to avoid constructing both SimpleBluez and legacy implementations.
- (Linux) Fixed concurrent access to scan result maps.
- (Linux) Fixed notification cleanup after abrupt BlueZ peripheral disconnects.
- (Linux) Fixed adapter and peripheral callbacks being cleared when `Adapter::get_adapters` or `Adapter::get_paired_peripherals` is called again.
- (Linux) Fixed `Peripheral::services()` to include advertised service data payloads.
- (Linux) Fixed random address types being reported as unspecified.
- (MacOS) Fixed characteristic and descriptor operations with standard UUIDs.
- (MacOS) Fixed notification callbacks to snapshot payload data before invoking the user callback.
- (MacOS) Fixed concurrent access to peripheral advertising data while scan updates are being processed.
- (MacOS) Fixed concurrent access to adapter peripheral maps while scan and connection events are processed.
- (MacOS) Fixed out-of-bounds read when parsing advertised manufacturer data shorter than 2 bytes.
- (MacOS) Fixed advertised service UUIDs overwriting service data payloads from the same advertisement.
- (MacOS) Fixed crash when reading descriptors whose values CoreBluetooth returns as numbers or strings, such as the CCCD or User Description.
- (SimpleBLE) Cleaned up `kvn::bytearray` slicing to avoid an unnecessary temporary allocation and resolve a Coverity iterator-container warning.
- (SimpleBLE) Fixed installed CMake package configs to include version files and separate target exports.
- (SimpleCBLE) Fixed allocation-failure handling in C string getters for adapter and peripheral identifiers and addresses.
- (SimpleBluez) Fixed custom peripheral D-Bus objects to use the connection's unique bus name instead of the unowned `org.simplebluez` name.
- (SimpleBluez) Fixed device update notifications to avoid retaining discovered devices.
- (SimpleBluez) Fixed concurrent access to adapter children while listing paired or bonded devices.
- (SimpleDBus) Fixed local `ObjectManager::GetManagedObjects()` calls to return the local object tree directly instead of blocking on a D-Bus self-call.
- (SimpleDBus) Fixed descendant proxies staying valid after an ancestor D-Bus object path is removed.
- (SimpleDBus) Fixed retained proxies remaining invalid after their D-Bus object path is removed and later added again.
- (SimpleDBus) Fixed exported proxies to return a D-Bus `UnknownInterface` error for method calls targeting unsupported interfaces.
- (SimpleDBus) Fixed a stack overwrite when extracting booleans from D-Bus messages.
- (SimpleDBus) Fixed `Holder::create` silently returning an empty holder when the given value was already a `Holder`.
- (SimpleJavaBLE) Fixed Windows JVM crashes when loading the native bindings with JDKs that bundle older MSVC runtime DLLs.
- (SimpleJavaBLE) Fixed duplicate Java peripheral wrappers replacing connect and disconnect callbacks for the same native peripheral.
- (Windows) Fixed `Adapter::get_paired_peripherals` and `Adapter::get_connected_peripherals` to avoid materializing invalid WinRT Bluetooth LE device IDs during enumeration.
- (Windows) Fixed `Peripheral::set_callback_on_disconnected` so user-initiated disconnects trigger the callback once without relying solely on WinRT's connection-status event.
- (Windows) Fixed `Peripheral::connect` to fail cleanly when Bluetooth is disabled after scanning but before connecting.
- (Windows) Fixed notification callbacks to safely log user callback exceptions instead of letting them escape the WinRT event handler.

**Removed**

- (Python) Removed support for Python 3.8 and 3.9. SimplePyBLE and SimpleAIBLE now require Python 3.10 or newer, and CI no longer builds Python 3.8/3.9 wheels.


## [0.14.0] - 2026-05-02

**Notes**

This release introduces the concept of `Backend` to the SimpleBLE API. Backends represent the underlying BLE implementation,
such as BlueZ on Linux, CoreBluetooth on macOS, and WinRT on Windows. These entities will become more relevant in future
releases as we move towards more elaborate workstreams, the first of which is the introduction of the Dongl backend.

The SimpleBLE Dongl is a suite of hardware and firmware products that bypass the host's BLE stack entirely, providing an
extremely consistent BLE experience across all platforms. Visit the [SimpleBLE Dongl](https://simpleble.org/dongl) website
to learn more.

**Added**

- (SimpleJavaBLE) Added `CompletableFuture` wrappers for blocking operations to allow clean asynchronous programming without blocking threads.
- (SimpleBLE) Elevated `Backend` class to the public API, enabling programmatical control of all available backends.
- (SimpleBLE) Introduced the Dongl backend for custom SimpleBLE hardware and firmware products.

**Changed**

- (SimpleJavaBLE) JNI API calls are now safely wrapped to catch C++ exceptions and bubble them up as Java `RuntimeException` instead of crashing the JVM.
- (SimpleJavaBLE) Updated `EventListener` interfaces in `Adapter` and `Peripheral` to provide default empty implementations.
- (Windows) Added configurable workaround for 3-second delay in disconnecting from a peripheral. **(Thanks, josmithua!)**
- (Android) Updated NDK version to r29.

**Fixed**

- (SimpleRsBLE) Fixed linker errors on some 64-bit Linux systems. **(Thanks, davidedellagiustina!)**
- (SimpleDBus) Fixed `bad_any_cast` exception in dictionaries with `ObjectPath` or `Signature` keys. **(Thanks, AndreiSvatko!)**
- (SimpleDBus) Fixed D-Bus parameter errors and strict validation rejections on BlueZ 5.83+ by properly skipping uninitialized optional properties. **(Thanks, piranna!)**
- (SimpleJavaBLE) Fixed missing macOS x64 `.dylib` artifact in the release package due to an omitted CI architecture target.
- (SimpleJavaBLE) Fixed JNI symbol resolution errors (`UnsatisfiedLinkError`) on `Adapter.isBluetoothEnabled()` and `isPaired` flags.
- (SimpleJavaBLE) Fixed `jvm.dll` initialization conflicts on Windows that prevented the native bindings from loading smoothly.
- (SimpleCBLE) Fixed remotely triggerable stack buffer overflows when handling manufacturer data and advertised services (EVE-2026-002, EVE-2026-003). **(Thanks, Mr-IoT!)**
- (SimpleBLE) Fixed stack buffer overflow in Dongl write function. (EVE-2026-001). **(Thanks, Mr-IoT!)**
- (SimpleBLE) Added missing export headers to `Config.h`.

**Special Acknowledgements**

We'd like to thank [Mr-IoT](https://github.com/V33RU) for reporting and providing patches for multiple security vulnerabilities (EVE-2026-001, EVE-2026-002, EVE-2026-003).


## [0.12.1] - 2026-02-12

**Added**

- (SimpleAIBLE) Added AI capabilities to SimpleBLE with an MCP and an HTTP server.
- (SimplePyBLE) Added `simplepyble.aio` module, providing an `asyncio`-compatible API with automatic callback cleanup and context manager support.
- (SimplePyBLE) Exposed `Adapter.set_callback_on_power_on`, `Adapter.set_callback_on_power_off`, and `Adapter.get_connected_peripherals` in Python bindings.
- (SimplePyBLE) Added `initialized()` method to `Service`, `Characteristic`, and `Descriptor` Python bindings.

**Changed**

- (SimpleCBLE) Modernized the library to match the C++ API, renamed internal files to `simplecble`, and migrated to standard classes with internal exception handling, including a fix for `Peripheral::underlying()`.
- (SimpleRsBLE) Modernized the library to match the C++ API.
- (SimpleRsBLE) Updated Minimum Supported Rust Version (MSRV) to 1.82.0 to resolve compatibility warnings with recent Rust compilers.

**Fixed**

- (SimpleBLE) Implemented `Adapter::get_connected_peripherals` in the C++ base frontend.
- (SimpleBLE) Improved `OperationNotSupported` exceptions to include the requested operation and characteristic UUID.
- (Linux) Added explicit capability checks for read/write/notify operations before invoking BlueZ operations.
- (Linux) Fixed `_cleanup_characteristics()` to handle exceptions per characteristic callback cleanup, preventing incomplete cleanup.
- (Windows) Fixed scan stop handling so `scan_is_active_` is updated correctly when WinRT reports scanning has stopped.

**Removed**

- (SimpleBLE) Removed the `simpleble-c` target and its associated source and header files from the `simpleble` package. Users should migrate to the `simplecble` library, which provides a compatible C interface.


## [0.11.0] - 2026-01-31

**Added**

- (SimpleDBus) Connection has a new `send_with_reply` method that doesn't block the underlying DBus event loop.
- (SimpleBluez) Added support for advertising as a peripheral.
- (SimpleBluez) Added support for exposing services and characteristics as a peripheral.
- (Linux) Added support for powering on and off the adapter.
- (Linux) Added configuration option to select between the system and the user DBus bus.
- (Python) Added type annotations.
- (SimplePyBLE) Added a REST API server.

**Changed**

- (SimpleDBus) Interfaces now host their own property objects.
- (SimpleDBus) Property change callbacks are now handled by the individual property objects.
- (SimpleBluez) Moved some files around, which might change the include paths for some users.
- **API CHANGE**: (SimpleBluez) API for accessing internal BlueZ objects has been made more flexible.
- (SimpleBluez) Migrated all internal classes to use `send_with_reply`.
- (SimpleDBus) `Holder` class now has templated methods for creating and getting values.

**Fixed**

- (SimpleDBus) The Holder class now has appropriate getters, setters and defaults for object paths and signatures.
- (SimpleDBus) Fixed several issues around handling of Signature and ObjectPath data types.

**Removed**

- (SimpleDBus) Removed individual create/get functions in favor of templated versions.
- **API CHANGE**: (SimpleBluez) Deprecated the use of the `SIMPLEBLUEZ_USE_SESSION_DBUS` environment variable in favor of a configuration option.


## [0.10.4] - 2025-12-29

**Added**

- Introduced scaffolding for advanced low-level features.
- Configuration option to select which BlueZ backend to use.
- (Android) Added support to set and retrieve the JavaVM pointer.
- (Linux) Added frozen BlueZ backend in preparation for upcoming changes.
- (SimpleDBus) Added dedicated Properties interface.
- (Dongl) Added scaffolding for Dongl backend.

**Changed**

- (MacOS) Use a single Adapter object across all users of the CoreBluetooth backend.
- (Android) Use a single Adapter object across all users of the Android backend.
- (SimpleDBus) Messages are now directly forwarded to the appropriate proxy object, no more chaining required.
- (SimpleDBus) Require Proxy factory method to handle proxy creation and registration.
- (SimpleDBus) Interface objects now store a weak reference to their proxy.

**Fixed**

- Improper handling of configuration settings when consuming SimpleBLE as a shared library.
- (MacOS) Freeze when attempting a double disconnection.
- (Android) Solved "local reference table overflow" error. *(Thanks Nicole S.!)*
- (Android) Fixed unexpected initialization of SimpleJNI.
- (SimpleDBus) Fixed race condition when handling property updates of DBus objects.
- (Linux) Fixed potential race condition when handling disconnection events.
- (Python) Fixed missing files in source distribution.

**Removed**

- (MacOS) Removed support for MacOS Catalina, Big Sur and Monterey.


## [0.10.3] - 2025-06-24

**Changed**

- (SimpleDBus) Interface creation is now done via a registry.

**Fixed**

- (Python) Fixed GIL issues introduced in v0.10.2.


## [0.10.2] - 2025-06-20

**Changed**

- (Windows) Experimental option to skip reinitializing the WinRT apartment on the main thread. Default is now to not reinitialize.

**Fixed**

- (Python) Fixed several deadlocks in the Python bindings related to new WinRT threading model.


## [0.10.1] - 2025-05-30

**Notes**

- The Rust bindings have undergone a major rewrite of their API, towards a more idiomatic Rust style and stream-based API.
- iOS and Android do not support powering on and off the adapter. Calling these methods will not have any effect on the adapter.
- Linux does have support for powering on and off the adapter, but further architecture changes are needed to properly expose this.
- Callbacks for power on and off events are currently only supported on Windows.
- Retrieving connected peripherals is currently only supported on Windows. More backends coming soon.

**Added**

- Functions for powering adapters on, off and querying their power state.
- Callbacks to monitor adapter power on and off events.
- (Windows) Added support for powering adapters on and off.
- (Windows) Added support for retrieving paired peripherals.
- (Windows) Added support for retrieving connected peripherals.
- (Python) Exposed the `Adapter::power_on()`, `Adapter::power_off()` and `Adapter::is_powered()` methods.
- (Android) Calls to Java methods are now checked for exceptions.
- (Java) Calls to Java methods are now checked for exceptions.
- (Android) Added support for requesting a specific connection priority via configuration. *(Thanks Nicole S.!)*
- (MacOS) Added support for powering adapters on and off.
- (Linux) Added configurable connection and disconnection timeouts. *(Thanks Kober Engineering!)*

**Changed**

- (Windows) Calls to the WinRT backend are now executed in a separate MTA apartment by default.
- (Android) Migrated to using the `simplejni` library for JNI bindings.
-  **API CHANGE**: (Rust) Migrated to streams for scan and connection events.
-  **API CHANGE**: (Rust) Migrated to streams for peripheral notifications and indications.

**Fixed**

- (Android) Fixed a bug where the GATT object would not be closed if a connection was lost. *(Thanks Nicole S.!)*
- (Rust) Fixed a race condition in the Rust bindings that would cause a crash if the adapter was deleted while a callback was in progress.
- Added missing operating system definitions for utils.
- (Linux) Use steady_clock instead of system_clock for timeout calculations. *(Thanks Kober Engineering!)*

**Removed**

- Source code of the `simpleble-bridge` project in favor of `simpledroidbridge`.


## [0.9.1] - 2025-04-24

**Important:**

 -  In the near future we will deprecate the `simpleble-c` target in favor of `simplecble`, which will be a drop-in replacement for the existing C bindings.
 -  The `simpleble-bridge` project has been renamed to `simpledroidbridge` and can be found in the root directory of the repository.

**Added**

- (Android) Implemented the following API functions:
  - `Adapter::scan_get_results()`
  - `Adapter::get_paired_peripherals()`
  - `Peripheral::rssi()`
  - `Peripheral::tx_power()`
  - `Peripheral::is_connectable()`
  - `Peripheral::is_paired()`
  - `Peripheral::manufacturer_data()`
  - `Peripheral::advertised_services()`
- (Java) Early preview of Java bindings.
- Configuration class to control the behavior of SimpleBLE internals as well as experimental features.
- SimpleCBLE: Moved SimpleBLE C bindings into a separate library.

**Changed**

- `Adapter::identifier()` method is non-const, as underlying const conditions can't be guaranteed.
- (Android) Callback functions are not handled on a separate, dedicated thread.
- (Windows) **(Experimental)** Calls to the WinRT backend can now be executed in a separate MTA apartment via feature flag.
- (Android) The `simpleble-bridge` project has been renamed to `simpledroidbridge`.
- Upgraded `fmt` dependency to version 11.1.4 and vendorized into the repository.

**Fixed**

- (Android) Some potential race conditions in the Android backend.
- (Android) Fixed handling of null objects.
- (Android) `Peripheral::address_type()` and `Peripheral::unpair()` had to be removed due to API level limitations.
- (Android) Potential duplicate callback invocations on builds with newer Android API levels.


## [0.9.0] - 2025-01-20

**Important: License has changed, please review the new license terms.**

**Changed**

- Removed unnecessary log print in MacOS backend. *(Thanks will-tm!)*
- Remove builders in favor of templated approach. *(Thanks jcarrano!)*
- Refactor code to use abstract classes and PIMPL idiom. *(Thanks jcarrano!)*


## [0.8.1] - 2024-11-05

**Added**

- (Android) Alpha preview of Android support.
- (SimpleDBus) Added templated version of creation and getter functions for Holder class. *(Thanks lorsi96!)*

**Changed**

- Implemented standalone ByteArray class derived from `kvn::bytearray`. *(Thanks tlifschitz!)*
-  **API CHANGE**: Notify and Indicate callback in C bindings now receive the peripheral handle as the first argument.

**Fixed**

- (SimpleBluez) Fixed improper handling of non `org.Bluez.Service1` objects within a `org.bluez.Device1` object. *(Thanks Kober Engineering!)*
- (MacOS) Fixed incorrect storage and retrieval with standard Bluetooth UUIDs inside the peripheral class. *(Thanks TellowKrinkle!)*
- (Python) Fixed incorrect handling of the GIL in certain functions. *(Thanks nomenquis and Medra AI!)*


## [0.7.X]

This entire series is dedicated to reviewing and updating the license terms of the project.


## [0.7.0] - 2024-02-15

**Added**

- Function to query the version of SimpleBLE at runtime.
- (Python) Missing API from SimpleBLE::Characteristic.

**Changed**

- (MacOS) Main adapter address is now hardcoded to allow caching based on adapter address. *(Thanks BlissChapman!)*
- (Python) Release GIL when calling `Peripheral.write_request` and `Peripheral.write_command`.
- (MacOS) Rewrote the entire backend.
- (MacOS) OperationFailed exception now contains the error message provided by the OS.

**Fixed**

- (MacOS) Remove unnecessary timeout during service discovery. *(Thanks BlissChapman!)*
- (MacOS) Return correct list of devices when scanning. *(Thanks roozmahdavian!)*
- (MacOS) Remove unnecessary timeout during characteristic notification. *(Thanks BlissChapman!)*
- (MacOS) Remove unnecessary timeout during operations on characteristics.
- (Windows) Failed connection attempt would not trigger an exception. *(Thanks eriklins!)*
- (Linux) Use correct UUIDs for advertized services. *(Thanks Symbitic!)*


## [0.6.1] - 2023-03-14

**Added**

- (Python) Generate source distribution packages.
- (SimpleDBus) Proxy objects keep track of their existence on the DBus object tree.

**Changed**

- Bluetooth enabled check was moved into the frontend modules. *(Thanks felixdollack!)*
- (Windows) Use the standard C++ exception handling model. *(Thanks TheFrankyJoe!)*

**Fixed**

- CI artifacts for non-standard architectures are now properly built.
- (SimpleBluez) Fixed incorrect handling of invalidated children objects.


## [0.6.0] - 2023-02-23

**Added**

-  Support for advertized services.
-  Support for GATT Characteristic properties.
-  Retrieve the MTU value of an established connection. *(Thanks Marco Cruz!)*
-  Peripheral addresses can now be queried for their type. *(Thanks camm73!)*
-  Tx Power is decoded from advertising data if available. *(Thanks camm73!)*
-  Logger now provides default functions to log to a file or to stdout.
-  Support for exposing advertized service data. *(Thanks Symbitic!)*
-  (Rust) Preliminary implementation of Rust bindings.
-  (Windows) Logging of WinRT initialization behavior.
-  (SimpleBluez) Support for GATT characteristic flags.
-  (SimpleBluez) Support for GATT characteristic MTUs. *(Thanks Marco Cruz!)*
-  (SimpleBluez) Support for advertized services.
-  (SimpleBluez) Mechanism to select the default DBus bus type during compilation-time. *(Thanks MrMinos!)*

**Changed**

-  Debug, MinSizeRel and RelWithDebInfo targets now contain their appropriate suffix. *(Thanks kutij!)*
-  **API CHANGE**: Log level convention changed from uppercase to capitalizing the first letter.
-  Updated ``libfmt`` dependency to version 9.1.0.
-  Unused ``libfmt`` targets removed from the build process.
-  (MacOS) More explicit exception messages.
-  (MacOS) 16-bit UUIDs are now presented in their 128-bit form.
-  (MacOS) Adapter address now swapped for a random UUID. *(Thanks nothingisdead!)*
-  (Windows) Reinitialize the WinRT backend if a single-threaded apartment is detected. *(Thanks jferdelyi!)*
-  (Windows) Callbacks for indications and notifications are now swapped if one already exists.

**Fixed**

-  Incorrect handling of services and characteristics in the Python examples. *(Thanks Carl-CWX!)*
-  Minor potential race condition in the safe callback.
-  Compilation-time log levels were not being set correctly. *(Thanks chen3496!)*
-  Missing function definition in C-bindings. *(Thanks eriklins!)*
-  (Linux) Peripheral would still issue callbacks after deletion.
-  (MacOS) Increased priority of the dispatch queue to prevent jitter in the incoming data.
-  (MacOS) Incorrect listing of advertized services. *(Thanks eriklins & Symbitic!)*
-  (Windows) Missing peripheral identifier data. *(Thanks eriklins!)*
-  (Windows) Multiple initializations of the WinRT backend.
-  (Windows) Incorrect initialization of the WinRT backend. *(Thanks ChatGPT & Andrey1994!)*
-  (Windows) Scan callbacks would continue after scan stopped.
-  (Windows) Disconnecting would prevent the user from connecting again. *(Thanks klaff, felixdollack & lairdrt!)*
-  (Windows) Uncleared callbacks when unsubscribe is called.
-  (Windows) Incorrect handling of non-english locale by MSVC. *(Thanks felixdollack!)*
-  (Windows) Disconnection callback would not be triggered on a manual disconnect. *(Thanks crashtua!)*
-  (Python) Type returned by ``simplepyble.get_operating_system()`` was not defined.
-  (SimpleBluez) Incorrect attempt to operate on an uninitialized DBus connection. *(Thanks jacobbreen25!)*


## [0.5.0] - 2022-09-25

**Important:**
 -  From this version onwards, the CMake target that should be consumed by downstream projects is ``simpleble::simpleble``.
 -  This version includes a breaking API change in the enumeration of services and characteristics.
 -  This version has brought in the files from SimpleBluez and SimpleDBus into the repository as subpackages.

**Added**

-  Multiple connection example.
-  Installation interface.
-  Logger level and callback can now be queried.
-  Characteristics can now list their descriptors. *(Thanks Symbitic!)*
-  Peripherals can now read and write characteristic descriptors. *(Thanks Symbitic!)*
-  Adapter object can now be queried to see if Bluetooth is enabled.
-  (Windows) WinRT exception handling.
-  (Windows) Accessor function to underlying OS objects of ``Adapter`` and ``Peripheral``.
-  (MacOS) Failures will now throw corresponding exception.
-  (SimpleBluez) Support for characteristic descriptors. *(Thanks Symbitic!)*
-  (SimpleBluez) Full support for all discovery filters. *(Thanks Symbitic!)*

**Changed**

-  Clearer layout of examples. *(Thanks Yohannfra!)*
-  ``AdapterSafe`` and ``PeripheralSafe`` will now catch all exceptions.
-  Selection of build type is now based on the  ``BUILD_SHARED_LIBS`` setting.
-  Consumable CMake target is now ``simpleble::simpleble``.
-  **API CHANGE**: ``BluetoothService`` class was replaced by the ``Service`` class.
-  Updated CMake minimum version to 3.21
-  Symbols are now hidden by default and use proper export mechanics.
-  Logger will print to std::out by default.
-  (MacOS) Stop throwing exceptions if Bluetooth not enabled. Print warning and no-op instead.
-  (Linux) Default scanning behavior switched to all devices.

**Fixed**

-  Made user callback invocations exception-safe.
-  Attempting to scan while connected will erase references to all existing peripherals.
-  CMake target ``simpleble::simpleble`` was removed in favour of ``BUILD_SHARED_LIBS``.
-  CMake target ``simpleble::simpleble-c`` was removed in favour of ``BUILD_SHARED_LIBS``.
-  Using the correct CMake functionality to export headers for all targets.
-  Corrected maximum length of manufacturer data on the C-api to 27 bytes. *(Thanks DrSegatron!)*
-  (Windows) Peripheral reads are now uncached. *(Thanks piotromt!)*
-  (Linux) Failure to set agent would trigger a crash.
-  (Linux) Spurious disconnection events during connection retries have been fully removed.
-  (Linux) Exceptions thrown during the deletion phase of a peripheral would not be captured.
-  (Linux) Characteristic cleanup function has been made exception-safe.
-  (SimpleBluez) Accessing the ``Paired`` property of ``Device1`` would only use the cached value.


## [0.4.0] - 2022-06-12

**Added**

-  Expose RSSI as a property of ``Peripheral``.
-  Utils function to identify the current platform.
-  (Linux) ``Peripheral::is_paired`` method to check if a peripheral is paired.
-  (Linux) ``Adapter::get_paired_peripherals`` method to list all paired peripherals.
-  Function to validate whether an ``Adapter`` or ``Peripheral`` object is initialized.
-  Logging hooks to capture logs from SimpleBLE and internal components.
-  Accessor function to underlying OS objects of ``Adapter`` and ``Peripheral``.
-  (Python) Python's Global Interpreter Lock (GIL) will be released during ``Peripheral.connect()``.
-  (Python) Keep-alive policies for function objects passed into SimplePyBLE.

**Changed**

-  Updated Linux implementation to use SimpleBluez v0.5.0.
-  Added support for Windows SDK 10.0.22000.0
-  Updated ``libfmt`` to version 8.1.1.
-  Cleaned up dependency management for ``libfmt`` and SimpleBluez.
-  ``Adapter::get_paired_peripherals`` will return an empty list on Windows and MacOS.
-  (Linux) **(Experimental)** Exceptions thrown inside the Bluez async thread are now caught to prevent lockups.
-  ``NotConnected`` exception will be thrown instead of ``OperationFailed`` when peripheral not connected.

**Fixed**

-  (MacOS) Known peripherals would not get cleared at the beginning of a scanning session.
-  (Windows) Known peripherals would not get cleared at the beginning of a scanning session.
-  Calling functions of uninitialized objects will now throw an exception instead of crashing.
-  (MacOS) Thread synchronization issues would cause certain peripheral actions to report failure.
-  (Windows) Behavior of ``write_request`` and ``write_command`` was flipped.
-  (MacOS) Behavior of ``write_request`` and ``write_command`` was flipped.
-  (Linux) ``on_connected`` callback was not being called.
-  (Linux) Spurious disconnection events during connection retries have been removed.
-  (Linux) Existing characteristic callbacks were not being cleared on disconnection.
-  (Linux) Characteristics are unsubscribed on disconnection.
-  (Linux) Missing agent registration that would prevent pairing from working.


## [0.3.0] - 2022-04-03

**Added**

-  Pairing functionality has been validated on all supported operating systems.
   In the case of Windows and MacOS, the user will be required to interact with
   an operating system popup to pair the device, while on Linux all pairing
   requests will automatically be accepted, with passcodes ``abc123`` or ``123456``.
-  Unpair command has been added, although the only working implementation
   will be the Linux one. Both Windows and MacOS require the user to manually
   unpair a device from the corresponding OS settings page.

**Changed**

-  Updated Linux implementation to use SimpleBluez v0.3.1.
-  Migrated to using safe callbacks from external vendor (kvn::safe_callback).


## [0.2.0] - 2022-02-13

**Added**

-  (Linux) Support for emulated battery service. *(Thanks ptenbrock!)*

**Fixed**

-  (Windows) Proper cleanup of callbacks during destruction.
-  (Windows) Async timeout reduced to 10 seconds.
-  (Linux) Returned characteristic value would be empty or outdated. *(Thanks ptenbrock!)*
-  (MacOS) Fixed a bunch of memory leaks and enabled automatic reference counting.
-  (MacOS) Fixed race condition.
-  (Python) ``write_request`` and ``write_command`` functions would accept strings instead of bytes as payloads. *(Thanks kaedenbrinkman!)*

**Changed**

-  Updated Linux implementation to use SimpleBluez v0.2.1.


## [0.1.0] - 2021-12-28

**Changed**

-  Referenced specific version of SimpleBluez to avoid breaking changes as those libraries evolve.
-  (Linux) When ``scan_stop`` is called, it is now guaranteed that no more scan results will be received.
-  Updated Linux implementation to use SimpleBluez v0.1.1.

**Fixed**

-  (Linux) Scan will never stop sleeping.


## [0.0.2] - 2021-10-09

**Added**

-  Safe implementation of ``Adapter`` and ``Peripheral`` classes.
-  CppCheck and ClangFormat CI checks. *(Thanks Andrey1994!)*
-  C-style API with examples.
-  Access to manufacturer data in the ``Peripheral`` class, for Windows and MacOS.

**Fixed**

-  Compilation errors that came up during development. *(Thanks fidoriel!)*
-  WinRT buffer allocation would fail. *(Thanks PatrykSajdok!)*
-  ``Adapter`` would fail to stop scanning. *(Thanks PatrykSajdok!)*
-  Switched WinRT initialization to single-threaded.

**Changed**

-  SimpleBluez dependency migrated to OpenBluetoothToolbox.


## [0.0.1] - 2021-09-06

**Added**

-  Initial definition of the full API.
-  Usage examples of the library.

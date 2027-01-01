# Original Kodi host lifecycle closure (source-only)

Audited exact Omega commit `a3a448d26b8d560a65655dab2cd122994dc4e146`.
Run `python3 audit.py <complete pinned Kodi checkout>`: 21 exact source
objects and order checks, tested locally. No Kodi executable, add-on,
network service, connection, credentials, or user profile was invoked.

## Genuine host boundary

A static built-in module is not a replacement for the Kodi host. Preserve
these original paths:

- `CApplication::Create`: RegisterSettings, CPU info, job manager,
  announcement manager, app messenger, keyboard manager, service stage
  one, logging; load settings and the profile manager, then stage two.
  This method also invokes avformat_network_init and is not an offline
  entrypoint for this diagnostic.
- `CServiceManager::InitStageTwo`: database manager → binary add-on
  manager → add-on manager Init → extension support → CVFSAddonCache Init.
  Other services (PVR, input, peripherals, power, media) remain dependencies.
  Even InitForTesting creates a network implementation and real database
  and add-on managers; it cannot be used as an offline substitute.
- `IAddonInstanceHandler` obtains actual AddonBase and CAddonDll through
  the BinaryAddonManager service, owns KODI_ADDON_INSTANCE_INFO,
  per-instance function tables and registered settings callbacks.
- `CVFSEntry` builds the VFS props, toAddon and toKodi tables, then calls
  CreateInstance. Its destructor calls DestroyInstance before deleting
  those three tables. CVFSAddonCache eagerly instantiates enabled VFS
  add-ons. Do not mark the original network-discovering VFS enabled.
- `CAddonDll::Create`: module load, global version checks, original
  Interface_Base::InitInterface, module ADDON_Create, optional C create
  callback, initialized state. Instance creation checks requested ABI,
  invokes the real create_instance callback and tracks the instance.
- `Interface_Base::InitInterface`: allocates actual global host and addon
  tables and installs callbacks for logging, settings, addon paths,
  localized strings and interfaces. It unconditionally initializes five
  service tables (General, AudioEngine, Filesystem, Network, GUIGeneral).
  The GUI table additionally initializes 24 original control/dialog/window
  interfaces. A null or hand-made replacement table is not this host.
- `CAddonDll::DestroyInstance` destroys tracked instances; last instance
  calls Destroy, which destroys module state before unload, deinitializes
  global tables in reverse order, clears settings and initialized flag.

## Static alternative and eventual strict lifecycle oracle

A first locally compiled static add-on can provide the three actual typed
entrypoints via a single explicit compiled registry. A future narrow
loader seam must preserve DllAddonInterface, mandatory/optional version
export semantics, CAddonDll version checks and host lifecycle. Existing
CAddonDll holds a concrete DllAddon pointer and calls Load/Unload and the
optional-version query, so the existing interface alone is insufficient.
Do not globally rename or pretend a desktop dlopen succeeds on Wii U.
Multiple SDK ADDONCREATOR modules additionally collide at the three
exports and CPrivateBase::m_interface singleton.

Before attempting a locally compiled offline module, assemble and test
the real host service closure above. Use one synthetic read-only sample in
memory and no enabled network add-ons. Positive proof: actual exported
version match, host allocates all original tables, actual create once,
instance receives correct type and version, callback table registration,
ordinary read/seek/stat/close on synthetic bytes, exactly one instance
destroy, module destroy then original host reverse teardown, no retained
handles. Do not claim real transport or original full Kodi until proven.

Negative proof: absent/incompatible export rejected before factory;
incompatible instance ABI rejected without invocations; factory failure
and missing instance handle must not be reported success; no reachable
m_usedInstances/host interface after failure or last destruction.
Review original partial-init paths carefully: a loaded module can fail
version checks before interface initialization; Destroy dereferences
toAddon under m_pDll guard, and CreateInstance records an instance even
after a failed callback if info exists. These are source observations,
not a demonstrated failure or an upstream fix.

Real host InitInterface and all callbacks are not yet linkable in the
current diagnostic bootstrap; deliberately do not use fake service
implementations or install an add-on.

## Smallest useful bootstrap next step

Start with real `CProfile` model Load/Save, not CProfileManager::Load
or CApplication::Create. Profile.cpp uses original XMLUtils with TiXmlNode
(TinyXML v1), distinct from existing TinyXML2 settings gate. Pin actual
TinyXML dependency and original XMLUtils paths; localized-date methods
bring XBDateTime and localization, so exclude uncalled date generation
via normal linker dead-code elimination, not a fake implementation.
Original CProfile::Load/Save can then be checked in-memory on synthetic
profile name, ID, directory, thumbnail and source/database flags, missing
ID fallback and stable roundtrip, no real profile, no account data or
access-control changes. Later actual CProfileManager requires original
CFile/CDirectory/CXBMCTinyXML, SpecialProtocol, settings and original
locking. Its malformed-file fallback deletes the profile file; future
tests must use only a private synthetic fixture and never user's profile.
This is source audit and next component plan only; no runtime claim.

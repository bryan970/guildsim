# GuildSim

WoW Forever guild addon and Windows helper, distributed separately from other projects on this account.

**[Download the installer](https://github.com/bryan970/guildsim/releases/latest/download/GuildSim-Setup.exe)**  |  [Release notes](https://github.com/bryan970/guildsim/releases/latest)

Current release: **0.2.0-beta.132**. A focused Retribution Paladin suite with native stat weights and gear comparisons. Use this installer instead of the earlier ZIPs.

The gear browser's **Loot availability** tab lists current and future gear by slot. Click its availability filter to cycle Upcoming, Available, Availability unverified and All loot. Availability is separate from simulation confidence. Available means a recorded non-raid acquisition route or a listed live dungeon source; inspect the tooltip for the basis. Unknown routes stay unverified. Upcoming crafts require raid materials, and unrevealed Justice raid pieces have no invented stats or DPS. After the announced opening, upcoming entries become unverified until their acquisition is checked. The ordinary Gear tab keeps confirmed-upgrade defaults.

## Install once

1. GuildSim works on its own. GearMatic is optional for importing linear stat weights.
2. Run **GuildSim-Setup.exe**. No Python, compiler, admin account or GitHub account is required.
3. Close WoW once. The helper detects a standard Forever installation; otherwise select `_forever_` once.
4. Enable **GuildSim Beta** and **WowSimsExporter**, then use `/guildsim`  >  **Update sims**  >  `/reload`.
5. Keep playing while the helper runs. Reload again when results are ready.

The helper can start with Windows. Closing its window leaves it running; reopen the GuildSim shortcut for progress or use **Quit helper** to stop it.

## Updates

The helper checks for the latest Ret engine and signed GuildSim release at launch and hourly. Enable **Install tested GuildSim updates automatically** in Settings to download and verify signed packages without another approval; activation waits for idle comparisons. With this option off, select **Install update** manually. Compatible updates work while WoW stays open, followed by `/reload`. The automatic setting is opt-in and persists across upgrades. Quiet notifications and release notes explain available changes.

An upstream WoWSims release can appear before a compatible GuildSim package exists. The update card states that clearly and links to the upstream notes; installation becomes available when a compatible signed GuildSim package is published. The installed Ret version always comes from the active release, including when cached release-check data predates an upgrade.

## Profiles

| Profile | Races | Status |
|---|---|---|
| Retribution Paladin | Human, Dwarf, Undead | Native DPS, stat weights, gear and weapon/enchant comparisons, catalogs and trinket combinations; Unsealed Wrath build |

Ret includes character-pane browsing, GearMatic imports and Forever stat handling, fixed catalog reference trinkets, independently simulated trinket pairs in both orders, creature-type/family profiles, Rune of the Dawn against Undead, partial-model/confidence labels, resumable native caches, custom farming targets, separate target-set weights and a local SQLite fight library. Leveling projections are labeled as level-60 models.

## Move an existing personal Ret setup

Choose the Ret character and **Move personal setup** in the helper. Select the old helper folder containing `config.json` and `output`. Settings, farming targets, reference trinkets, remembered pools, saved requests and fight history are copied locally. GuildSim validates its workflow before handoff and waits for the existing helper's active work to finish. Original helper files and SavedVariables remain available for rollback.

## Beta limits

In-game guild acceptance testing is required. Native item-effect coverage is incomplete; partial-model and statistical-error labels remain visible. GearMatic is optional and is not bundled or modified. The Windows installer is not Authenticode signed; update metadata uses a separate Ed25519 release signature.

## Source and credits

The release archive includes GuildSim source and dependency notices. Native engine: [WoWSims Forever](https://github.com/wowsims/forever), pinned to stable v1.0.146 plus merged healing-proc correction, commit `a04b1478e8bd6305b8d318d51195fcb369f7fe2c`. Native entry points register Retribution and shared item effects only; upstream spell mechanics are unchanged. Exporter: [WowSimsExporter](https://github.com/wowsims/exporter). Both retain their MIT notices. GuildSim-owned code is MIT licensed. GearMatic retains its own license.

Not affiliated with Blizzard, WoWSims or GearMatic.
# Engine release checks

GuildSim beta 27 works without GearMatic. Standalone results show Up to date when simulations match your capture. Import-only controls appear when the optional integration is available. Stale-result and item-coverage checks remain active. WoWSims v1.0.41 and the Ret model are unchanged.

The repository also checks upstream daily and when its engine pin changes. A newer release opens or updates one maintenance issue; updating the bundled pin closes it. Engine changes are rebuilt and tested before they enter the signed GuildSim update channel. Guildmates do not need a compiler or a separate engine download.

Weapon results invalidated by a gear or talent change remain listed as saved results needing an update, with DPS withheld until they match the new capture. Explicitly requested and inspected weapons are included in comparisons even when absent from the default phase catalog; unsupported variants retain an error instead of an invented score.

## Hit and imported weights

Full fight comparisons include melee hit, misses and the cap. The login audit warning about linear item scores concerns imported GearMatic weights: those fixed weights do not recompute when another gear swap crosses a cap. Use the GuildSim full comparison for cap-sensitive choices and update weights after changing gear.

The native Ret regression test fixes every other input and checks 0%, 4%, 8% and 12% melee hit against a level-63 boss from behind. Over 1,000 fights, miss totals fall to zero at 8%; DPS at 8% and 12% is identical with the fixed seed. Run `go test -tags with_db ./ret -run TestNativeRetMeleeHit -v` from `engine`.

Staged updates now retain their signed metadata and can be recovered after restarting the helper without downloading again. Recovery rechecks the signature, release integrity and anti-rollback sequence; activation waits for simulations to become idle. Routine updates only require `/reload` afterward. Old staged markers without signed proof are revalidated through the normal update feed.


## Share results and review proposals

All participants need beta8 or later and must be online in the same guild. Open `/guildsim guild` (or `/gsimguild`) and enable **Sharing** on each participating character. It is off by default. **Share current** sends the character's build, equipped gear, encounter assumptions, engine identifier and result summary to opted-in guildmates. **Request reports** asks opted-in online clients to share. No account path, SavedVariables export, credentials or remote desktop access is included.

Select a received report, edit the proposed encounter values and add an optional note, then **Send proposal**. The recipient sees the sender and all proposed values. Nothing changes until they click **Accept & capture**. They reload to save the request, let their own helper simulate, and reload for results. Decline leaves their settings unchanged. Proposals cannot change the engine, equip items, spend talent points or execute code. Gear and talent suggestions belong in the note and are performed by the player.

Received reports remain local. After `/reload`, use **Open guild review** in the desktop helper to inspect the shared gear, build, assumptions and metrics. Reports are marked partial/stale or as using another engine; compare like-for-like scenarios. This is in-game sharing while online, not always-on communication between desktop helpers. Two-client mocked transport tests cover chunking, replays, membership, consent and acceptance; live two-player guild acceptance testing is still required.

## Beta9 engine refresh

Beta9 ships WoWSims Forever v1.0.41 (775eed4e42d7f4cad5012328000edf189446cee8), with the current public Ret presets, rotations and item data. Engine-dependent weights and comparisons refresh after activation; scenario settings, farming targets, fixed reference trinkets and fight history stay local. A database phase is a sim filter, not proof that a weapon is obtainable. Nightfall and Sulfuron Hammer remain hypothetical until their acquisition routes are confirmed.

Focused comparisons run by default. Full catalog runs require an explicit request. Personal scenarios, targets, reference trinkets and fight history survive upgrades. Native weights use up to eight logical processors; smart comparison scheduling respects its CPU budget.

## Compact helper

The main window contains character selection, comparison progress and update status. Folder setup, startup, request watching, full catalogs, history, migration and guild review live under **Settings**. Full catalog is a one-run choice; focused runs remain the default. Closing the window keeps the helper running; use Settings > Quit helper to stop it.

Routine updates preserve the addon loading contract, generated results and SavedVariables. First installation, missing dependencies, or a changed addon file list/loading contract still require closing WoW; the helper detects these cases before writing. No game commands are automated.

Fishing equipment is excluded from capture queues, comparisons and the gear browser, including the Forever Primitive Fishing Pole. Equip combat gear before capturing a sim baseline.

The gear browser opens with Upgrades only enabled: positive simulated gains, excluding statistical ties, stale results and partial models. Uncheck it to browse the full catalog.

Ring views use the selected ring slot and preserve each replacement result with its own precision and uncertainty. Upgrade mode excludes screening estimates. The footer states tested coverage and focused versus full catalog scope. Clearly positive refined candidates receive final comparisons, alongside the top three candidates per slot.

Local hourly maintenance can build and validate new upstream releases into signed GuildSim packages; see MAINTENANCE.md. This requires the computer and Codex to be available. Failed validation preserves the installed release.

Weapon upgrades default to confirmed results. When a weapon proc rate is provisional, the browser explains why positive comparisons are hidden. Select **Include proc estimates** to inspect current, sufficiently sampled gains with a proc-rate warning; unsimulated, stale, low-precision and statistical-tie rows stay excluded from Upgrades only.



Beta41 includes stable v1.0.41 (aef130751fa51322d9c94d91d5f6dfd7e8b6067e) and official merged source d52dd5aa61a8e0c0cae9e9b5151ced901159592f. Raid-log weapon rates #1536 model Rotcleaver at measured 2 PPM and Abysswalker at measured 1.5 PPM. Other newly observed rates retain uncertainty labels. Merged hotfix #1535 updates spell data through push 115019. Protocol files are identical to beta40 and existing bindings are retained. Preserve all verified gear and personal settings.


Beta42 incorporates official merged source 775eed4e42d7f4cad5012328000edf189446cee8. Changes since beta41 are web CSV file naming and generated spell-name aliases (Hexcalibur, Rotcleaver, Skyshatter and Yjnraathma). Item records, spell data, proc mechanics and protocols are identical to beta41. This release refreshes source provenance; it makes no DPS or gear changes. Keep cached simulations and rebuild published payloads with the current provenance.


Beta43 promotes the already incorporated source 775eed4e42d7f4cad5012328000edf189446cee8 to its new official stable tag v1.0.42. ENGINE_COMMIT, ENGINE_MERGED_COMMIT and ENGINE_RELEASE_COMMIT now all identify that commit. No source, protocol, gear or model changes from beta42; no new proc evidence. Refreshed the helper label, package metadata and public provenance. Preserve all existing settings and caches.


Beta44 incorporates official merged source c6df075807515fcb287321ed494fa28d2f107108 over stable v1.0.42 (775eed4e42d7f4cad5012328000edf189446cee8). Merged #1541 fixes duplicate equipped rings/trinkets and suffix matching in the WoWSims website batch picker. GuildSim does not use that picker. No item, spell, proc, protocol or Ret rotation changes. Preserve GuildSim selected-slot comparisons and candidate caches; refresh result provenance for the new source pin.


Beta45 promotes the already incorporated source c6df075807515fcb287321ed494fa28d2f107108 to official stable v1.0.43. Stable, actual and merged source pins now agree. No source, protocol, gear, proc, rotation or native binary changes from beta44. Refresh labels and signed metadata; keep all personal settings, selected-slot comparisons and cached candidate results.


Beta46 incorporates official merged source 09ff1b358ce507215275f1a429d74ef9694b6c68 over stable v1.0.43 (c6df075807515fcb287321ed494fa28d2f107108). Merged #1543 recounts 21 weapon proc rates including target-killing procs; #1545 corrects mana-regeneration row attribution; #1546 fixes no-defense-type proc-trigger damage to always hit without crits. Protocols are unchanged. Preserve verified gear and measured/observed labels. The helper says it is waiting for a tested package rather than claiming a build is running.


Beta47 promotes the already incorporated source 09ff1b358ce507215275f1a429d74ef9694b6c68 to official stable v1.0.44. Stable, actual and merged source pins now agree. All 21 weapon rate corrections and core fixes shipped in beta46 are retained. No new source, protocol, gear, proc, rotation or native binary changes. Keep the corrected waiting-for-package message, personal settings and candidate caches.


Beta48: every sim request compares the entire viable Ret item and two-handed weapon catalog, including known current raid loot. No limited-run checkbox or second optional pass. Fishing gear and unusable items stay excluded; damage/mana stats, set pieces, trinkets, relics and effects stay eligible. All viable swaps receive final native paired comparisons; matching caches remain reusable. Raid source discovery is incomplete and is not a claim that all server loot has been revealed.


Beta49 incorporates official merged source 8fc7a0be09abc6fcd25379b3dfe5483a134f960a over stable v1.0.44 (09ff1b358ce507215275f1a429d74ef9694b6c68). The sole source change is mage website hit-cap configuration (#1549). Ret mechanics, items, spells, procs and protocols are unchanged. Preserve exhaustive catalog defaults, current raid source metadata, personal settings and all reusable caches. An active catalog run must finish or be paused by the user before activation.


Beta50 incorporates official merged source fbf9bda9bc6c5f487b6dcd3ea24664e384c703d9 over beta49. Mage-only correction #1550 scales lower-rank Frostbolt Winter's Chill chance by cast time. Ret mechanics, item database, spells, procs and protocols remain unchanged. Preserve exhaustive viable catalog defaults, raid sources and all caches. Leave active comparisons uninterrupted; stage updates until idle.


Beta51 compares all item swaps with the equipped slot's enchant applied to both items. Candidate enchants never change the gear ranking; paired slots use their own baseline enchant. Item cache namespaces and payload policy are versioned so old unequal-enchant results and snapshots cannot be reused as current. Tooltips disclose the assumption. Preserve weapon caches, all viable catalog coverage, personal setup and fishing exclusions. Armor comparisons run first. The user authorized stopping the old run and restarting with this correction.


Beta52 promotes already incorporated source fbf9bda9bc6c5f487b6dcd3ea24664e384c703d9 to official stable v1.0.45. Stable, actual and merged source pins agree. No source, protocol, item, proc, Ret model or native binary changes. Preserve beta51 equal-slot-enchant handling, cache namespaces, tooltip disclosures and the active full-catalog run. Stage until idle; do not interrupt comparisons for this label refresh.


Beta53 incorporates official merged source b493565a7fd2627997bb742643b360eb11ef4d6d over stable v1.0.45. Prism of Duality now has an observed 2.8 cast-time PPM harmful-spell proc, equal Nature/Arcane selection and triple damage against Elf targets. Soulrip Staff uses observed 2.1 PPM but is not Paladin gear. Elf creature family added; regenerate protobuf bindings. No new gear IDs. Preserve observed-rate uncertainty, equal slot enchants, exhaustive catalogue, settings and valid caches. Stage until idle without interrupting the active run.


Beta54 promotes the already incorporated source b493565a7fd2627997bb742643b360eb11ef4d6d to official stable v1.0.46. Stable, actual and merged source pins agree. No source, protocol, item, proc, Ret model or native binary changes from beta53. Retain observed Prism/Soulrip rates, Elf support, equal slot enchants, full viable catalogue coverage and reusable caches. Stage until idle without interrupting active comparisons.


Beta55 incorporates official merged source 9f3117c49f5d12b734d5ed379c665fb838663cc1 over stable v1.0.46. Spell-school hits now roll base and bonus power independently, with rounded base rolls and separate rolls per area target. Ret Judgements, Exorcism, Hammer of Wrath and shared item damage use the corrected model. Item database, proc rates and protocols are unchanged; existing generated bindings retained. Some Paladin damage-spread evidence remains open upstream. Preserve observed-rate labels, equal enchants, exhaustive catalogue coverage and all personal settings. Stage until idle; do not interrupt active comparisons.


Beta56 incorporates official merged source 953866f6f16ee4bddaa25630d6eb3829848cf175 over beta55 and stable v1.0.46. Deathbringer changes from assumed 1 PPM to observed 2 PPM, with its uncertainty label retained. This one-handed axe remains excluded from the Ret two-handed catalogue. No new gear IDs or protocols. Retains the beta55 spell-roll correction and all previous verified gear, equal enchants, full viable catalogue coverage, settings and caches. Stage until idle without interrupting active comparisons.


Beta57 incorporates official merged source 5bb3c7237b5ddb832b63d5a63fc9817455062b92 over stable v1.0.47. Mana and energy regeneration use lazy tick credits, auras expire at their exact times, and dot actions/aura reads run with fewer allocations. Mana accounting includes channel and maximum-mana transitions. No new gear IDs, proc rates or protocol definitions. Retain existing bindings, observed uncertainty, equal enchants, exhaustive catalogue coverage, personal setup and caches. Stage until idle without interrupting active simulations.


Beta58 incorporates official merged source aedc2989f8d03515f6d7200dd56c0d093452cf47 over stable v1.0.48 at 86fff891b75870d453de9d05cc3de18552f4dd4d. New changes only affect the upstream website stop/results tour and spell-store build input metadata. Generated item/spell databases, native mechanics and protocols are unchanged. Preserve verified gear, equal slot enchants, exhaustive catalogue, observed uncertainty, personal setup and reusable caches. Stage until idle without interrupting active simulations.


Beta59 incorporates official merged source 72db81e866a6b309fe67fdd910b01fd91b480102 over stable v1.0.51 at 142a769c2f8f01f8647fe8384af83efdae5a968f. Official queue, RNG, metric and Paladin seal optimizations reduce allocations. Measured boss tuning and an Onyxia first-ground-phase encounter are included. Holy preset changes add no Holy engine to this Ret-only suite. No item additions or proc-rate changes. Regenerate protobuf bindings for additive target and preset fields. Preserve personal scenarios, equal enchants, exhaustive catalogue, uncertainty labels and reusable caches. Stage until idle without interrupting active comparisons.

Beta59 includes official #1558, which corrects the Holy healing snapshot after the measured raid-target changes. The previously failing gate must pass before publication. No local expected results or mechanics are edited.


Beta60 promotes already incorporated official source 72db81e866a6b309fe67fdd910b01fd91b480102 to stable v1.0.52. Stable, actual and merged pins agree. No source, protocol, item, proc-rate or native model changes from beta59. Preserve measured encounter changes, Ret performance improvements, equal enchants, full viable catalogue, personal scenarios and caches. Stage until idle without interrupting comparisons.


Beta61 incorporates official merged database hotfix 7d4feebe8ba59cde6238bdca65862ac61e91dfed over stable v1.0.52 at 72db81e866a6b309fe67fdd910b01fd91b480102. Adds Bracers of the Unmade King (280208), including the official stats and final native catalogue eligibility. No existing item stats, proc rates, mechanics or protocols changed; Ring of Feral Hunger is unchanged. Preserve equal slot enchants, exhaustive catalogue, personal scenarios and reusable caches. Stage until idle without interrupting active comparisons.


Beta62 incorporates official merged source 5d7df500f41698fb7bee6680962767cc1cd222f2 over stable v1.0.52. Quel Serrars Sanctuary uses measured 2 PPM and includes 13 Defense. The Defense skill parse supplies Blade of the Basilisk and defensive foods. These one-handed weapons stay excluded from the Ret two-handed catalogue. Mage raid presets are unrelated. No new gear IDs or protocols. Retain Bracers of the Unmade King, equal slot enchants, exhaustive catalogue, personal scenarios and caches. Stage until idle without interrupting active comparisons.


Beta63 incorporates official merged source 8adde720f85d9f22c6a02b4e79b1950440d2e24d over stable v1.0.52. The upstream website importer names an unreadable profession in its error message. GuildSim does not use that website importer. No item, proc, native model or protocol changes. Retain verified gear, equal slot enchants, exhaustive catalogue, uncertainty labels, personal scenarios and caches. Stage until idle without interrupting active comparisons.


Beta64 promotes already incorporated official source 8adde720f85d9f22c6a02b4e79b1950440d2e24d to stable v1.0.53. Actual, merged and stable source pins agree. No item, proc, protocol or native model changes from beta63. Retain Bracers of the Unmade King and verified proc data, equal slot enchants, full viable catalogue, uncertainty labels, personal scenarios and caches. Stage until idle without interrupting comparisons.


Beta65 incorporates official merged source fe8d17ea5a0b20e7a240739cdeaef6c820d7e201 over stable v1.0.53. Amalgamation Splitter gains an observed 2.1 PPM Split proc and triple damage when applied from the front. The rate remains provisional because it comes from two Paladin wearers. This one-handed axe stays excluded from the Ret two-handed catalogue. No new item IDs or protocols. Preserve all verified gear, equal slot enchants, full viable catalogue, uncertainty labels, scenarios and caches. Stage until idle without interrupting active comparisons.


Beta66 incorporates official stable v1.0.54 at 0f8644400191e196ec8321157007daa18a5b5746. Raid loot sources are added for 216 existing items. Phase metadata changes for 21 items. No new item IDs, item stats, proc rates, native mechanics or protocols changed from beta65. Ring of Feral Hunger gains its Barrow Deeps trash source. Retain observed proc uncertainty, verified gear, equal slot enchants, exhaustive catalogue coverage, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta67 incorporates official merged source 9b898b2f5ac957217d5ae44e20585bb05aceca0b over stable v1.0.54. Weapon Spell Power has current raid formula sources. Four Dust to Dust off-hand and shield enchants become phase 1. Unavailable Molten Core drop routes are removed. Eskhandars Right Claw gains its Hyjal source. No new gear IDs, item stats, proc rates, native mechanics or protocols changed. Preserve verified gear, equal slot enchants, exhaustive catalogue, observed uncertainty, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta68 incorporates official stable v1.0.55 at 3e9640d89ed44931b70a16ec22a73e01122b3093. The weapon-rate recount includes Paladin logs and promotes ten rates to measured. Destiny changes from observed 1.05 to measured 1 PPM. Hexcalibur changes to measured 2 PPM and Treants Bane to measured 2.05 PPM. Windreaper gains an observed 2 PPM model. Other uncertain rates keep their labels. Warrior preset changes remain outside this Ret-only suite. No new item IDs or protocols. Preserve verified gear, equal slot enchants, exhaustive catalogue, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta69 includes stable v1.0.56 and the user-requested, reviewed raid item hotfix from proposal #1582 at ec42bd7a3d745f0c1d15307345b7112d498dc1e3. Corrected hotfix ordering prevents stale synthetic cache rows from overwriting newer server data. The database changes 362 existing items, including 287 item-level increases, five weapon speeds and three spell effects. No new item IDs. Regenerate protobuf bindings for the additive raid-filter field. Stable and merged pins remain d739cb8e3429afdbf10bb7274eca918ec5fa8b6d. Keep measured and observed proc labels, equal slot enchants, exhaustive viable catalogue, personal choices and cached history. The user authorized stopping the obsolete run and restarting with corrected stats.


Beta70 incorporates official merged Juju Flurry changes at cda92b2e9852fd057c79b1168334e43a9cd30902 over stable v1.0.56. Weapon damage helpers apply the faster, lighter swing adjustment consistently, including Seal of the Crusader. Juju Flurry is available without changing personal consumables. The reviewed PR1582 hotfix is merged without conflicts and all 362 corrected item records are preserved exactly. Three spell effects and the importer correction remain. Bindings are retained after byte-identical protocol checks. Preserve equal enchants, exhaustive catalogue, uncertainty labels, personal setup and caches. Stage until idle without interrupting the active raid catalogue rerun.


Beta71 incorporates official merged source adeb59d91b252d45bb1488750665573a1c717adc over stable v1.0.56. Raid hotfix #1582 is merged upstream. The complete database and generated combat spell data are identical to beta70, preserving all 362 corrected raid items. The importer handles identical cache records using the later file position. Website changes clarify mana event labels and prevent clipped timeline tooltips. No Ret model, item stat, proc rate or protocol changes from beta70. Keep existing bindings, equal enchants, exhaustive catalogue, uncertainty labels, personal setup and caches. Stage until idle without interrupting active comparisons.


Beta72 incorporates official stable v1.0.57 at 18192025abbbbe83425f7c38a23772078621490f. Stable, actual and merged source pins agree. The database refresh changes only spell-store build inputs and SIML spell-name aliases from beta71. Item records, generated spell data, native mechanics, proc rates and protocols are unchanged. All 362 raid item corrections remain included. Preserve existing bindings, equal enchants, full viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta73 incorporates official merged source e52b44f22d984586386a595eb6a9f9f71d0ed0bb over stable v1.0.57. Upstream adds game-file tooltips and exports character damage/healing multipliers and starting form for tooltip display. Regenerate bindings for additive PlayerStats fields and DoneMultipliers. Equipment records and generated combat spell data are unchanged, preserving all 362 raid item corrections. The Needler comment changes from 38 to 39 without changing its proc implementation. Warrior stance reporting is outside this Ret-only suite. Preserve equal enchants, full viable catalogue, observed uncertainty, personal setup and caches. Stage until idle without interrupting active comparisons.


Beta74 promotes the previously incorporated tooltip/stat reporting source to official stable v1.0.58 at e52b44f22d984586386a595eb6a9f9f71d0ed0bb. Actual and merged source advance to 710709cf2f5ce14f1abfaff4ecbda9c9a04d4a2a for Elemental Shaman preset changes. Those presets are outside the Ret-only suite. No item, spell, proc, Ret model or protocol changes from beta73. Keep existing generated bindings and all 362 corrected raid items. Preserve equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta75 incorporates official stable v1.0.69 at c34903c57d3e554ac7123d03ae353082537e5cfa and merged source bac973f933a7a1e6d1fddf366788516a19efa668. The main database adds 31 equipment IDs and updates 470 existing records, including 318 scaling/stat changes, 138 equip quantities and 17 source changes. Premier PvP gear stays phase 1. All previously verified gear IDs remain. Binary spells gain the measured Spell Piercing miss reduction, health regeneration auras are parsed, targets can carry mana, and December class tuning and set registrations are included. Abysswalker triple damage against Undead/Demons has new log evidence. Its measured 1.5 PPM is retained. Eskhandars Right Claw 1.5 PPM is promoted to measured. Ret gains an Unsealed Wrath preset without changing personal gear, rotation or scenarios. Regenerate five changed protocols. GuildSim respects limitQuantity when comparing category-limited gear, including two Artisan pieces. Preserve equal enchants, exhaustive viable catalogue, uncertainty labels, personal choices and reusable caches. Stage until idle without interrupting the active run.


Beta76 promotes the already incorporated source bac973f933a7a1e6d1fddf366788516a19efa668 to official stable v1.0.70. Actual, merged and stable source pins agree. No source, protocol, equipment, spell, proc or native model changes from beta75. Premier PvP gear remains in phase 1. Retain all verified raid and PvP hotfix data, category equip quantities, equal slot enchants, exhaustive viable catalogue, uncertainty labels, personal choices and reusable caches. Stage until idle without interrupting active comparisons. GuildSim packaging retains an existing database binary when all decoded records match. This preserves native cache identity across label-only updates. Changed databases use deterministic encoding.


Beta77 incorporates official merged source f322b79d78c280f448d63476a98e7f3980ab4cbe over stable v1.0.70. Upstream website links ask which settings categories to import and repair target/dummy inputs after loading. Three additive reference-stat presence flags preserve an explicitly chosen Strength through settings and SIML round trips. Regenerate Go bindings and validate SIML parsing/printing. Equipment records, combat spell data and proc rates are unchanged. Preserve all verified raid/PvP hotfix data, equal enchants, full viable catalogue, category equip limits, uncertainty labels, personal scenarios and reusable caches. Keep database encodings when decoded records match. Stage until idle without interrupting active comparisons.


Beta78 incorporates official stable v1.0.71 at b28de95e069b936ef47803a2a24d80c511d351cd. Actual, merged and stable source pins agree. The only source change adds download guidance to upstream release notes. Equipment records, combat spell data, proc rates and protocols are unchanged from beta77. Keep existing bindings and all verified raid and PvP hotfix records. Preserve equal enchants, exhaustive viable catalogue, category equip limits, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta79 incorporates official merged source 0824b6242e9acf24a82e699af9dca27fc18d09b9 over stable v1.0.71. The database adds seven equipment IDs without changing existing stats. New items include Drazhuul, Harvester of Empires, Mantle of Desire and five other pieces. Core DoT extensions respect duration caps and deal a full tick at an extended end between ticks. New Druid and Shaman relic handling stays outside the Ret-only engine. No Ret proc rate or protocol changes. Keep existing bindings and all verified raid and PvP hotfix records. Preserve equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta80 incorporates stable v1.0.72 at fb9076952af54f5320414483e85e49fc091680fe and official merged source 0413794df13ccefc801c7fd2b789ecb720919c76. Hyjal loot routes cover 24 existing items across eight bosses. Creature-specific stats are restored on six items: spell damage against Beasts and attack power against Giants. Nine optional camp buffs use the stronger effect when paired with an equivalent raid buff. Personal buff choices stay unchanged. Regenerate bindings for additive RaidBuffs fields. Warrior rotation and CI cache changes stay outside the Ret-only suite. No new gear IDs or proc rates. Preserve all prior verified gear, equal enchants, full viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta81 promotes the already incorporated official source 0413794df13ccefc801c7fd2b789ecb720919c76 to stable v1.0.73. Actual, merged and stable source pins agree. No new source, protocol, item, proc or combat model changes from beta80. Retain all six creature-specific stat corrections, 24 Hyjal loot routes and nine optional camp buff models. Keep existing bindings, identical database encodings, equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta82 incorporates official merged source cb84aeb9ad0e71902ae6dff1c62866937c628a99 over stable v1.0.73. Oil of Immolation gains its periodic damage model: five 50 Fire ticks, three seconds apart, within five yards over 15 seconds. It uses category 79 rather than the potion timer and is reused after its aura expires. Cloak of Fire and Thunderbrew Boot Flask stop ticking damage when out of range. The consumable database adds Oil of Immolation and marks 47 existing damage consumables. Regenerate bindings for the additive Consumable.damages field. Equipment stats, gear IDs and proc rates are unchanged. Personal consumables stay unchanged. Preserve verified gear, equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and caches. Stage until idle without interrupting active comparisons.


Beta83 includes official stable v1.0.74 at cb84aeb9ad0e71902ae6dff1c62866937c628a99 and merged source b977137a610c4c9a469630cf5353463027b66c7b. The new merge groups Bogling Root with Physical Damage elixirs in the upstream website picker using counts_with_elixirs. Combat models, item records, consumable records, proc rates and protocols are unchanged from beta82. Retain existing bindings, Oil of Immolation support, creature-specific stats, Hyjal loot routes and all verified gear. Preserve equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta84 incorporates official merged raid-proc recount #1641 at 91da52dadbb1f20782331d737e4e748df5d854c1 over stable v1.0.74. Hexcalibur changes from measured 2 to 2.1 PPM after correcting for its live weapon speed. Six existing weapon proc rates are revised, and Matron's Call gains an observed 3.75 cast-time PPM healing proc with an Onyxia Whelpling model. Secare'alas moves to measured 2.9 PPM. Rumination retriggers only missed white swings from its own hand. Rumination, Matron's Call and the other revised one-handed weapons stay excluded from the Ret two-handed catalogue. Hexcalibur remains eligible. Destiny stays measured 1 PPM, Rotcleaver 2 PPM and Abysswalker 1.5 PPM. No new gear IDs, item stat or protocol changes. Keep existing bindings, observed-rate uncertainty, verified gear, equal enchants, exhaustive viable catalogue, personal setup and caches. Stage until idle without interrupting active comparisons.


Beta85 includes stable v1.0.75 and official merged source 30719d894e2140f8041bc0dbc976c8dfafbecade. Legwraps of Gathering Flame gain their doubled healing and spell damage while standing still. Movement removes the extra half, which returns after five seconds without movement. Ironforge Greathammer gains its existing observed 2.95 PPM Firebolt model. Aura uptime excludes prepull intervals. QuestieDB 1.1.15 refreshes sources for 136 existing main items, including nine Onyxia drops and Bracers of Royal Authority. Two Hakkari capes move to phase 1. Four Dust to Dust enchant sources gain quest metadata. Tooltips use computed sell prices and current spell penetration wording. Warrior presets stay outside the Ret suite. No new gear IDs, base item stats, proc-rate or protocol changes. Preserve verified gear, equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and caches. Stage until idle without interrupting active comparisons.


Beta86 promotes the already incorporated source 30719d894e2140f8041bc0dbc976c8dfafbecade to official stable v1.0.76. Actual, merged and stable source pins agree. No new source, protocol, gear, item-stat, proc-rate or combat model changes from beta85. Retain Gathering Flame standing-still bonuses, the observed Ironforge Greathammer proc, updated QuestieDB and Onyxia loot routes. Preserve all verified gear, equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta87 incorporates official merged source a9131cb9ac840a32c3e6036a3c257de3a538fa70 over stable v1.0.76. Elemental Sharpening Stone gives its melee crit to both hands, with two stones stacking. Ranged and spell crit stay unchanged. A single stone on a Ret two-hander still gives two percent melee crit. Weapon swaps remove and restore the relevant aura. Official database regeneration changes tooltip metadata and SIML aliases only. Main and leftover databases, gear IDs, item stats, proc rates and protocols are identical to beta86. Retain existing bindings and database encodings. Preserve verified gear, equal enchants, exhaustive viable catalogue, uncertainty labels, personal consumables, setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta88 includes stable v1.0.77 and official merged source 8d9d574f441010c9319b9912fdf9b198a5ddff22. Merged #1640 prevents weapon procs and combat enchants from firing on Druid form specials and their Windfury hits. White swings remain eligible. Equip procs and Recovery retain their own rules. The new guard requires FeralCombatEnabled, so Paladin attacks keep their existing proc rules. Blackhand Doomsaw evidence gains a ruling reference without changing its rate. Main and leftover databases, gear IDs, item stats, proc rates and protocols are unchanged. The maintenance checker combines stable and merged file changes when both arrive together, including protocol detection. Preserve verified gear, equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta89 incorporates official merged #1649 at 18adf0206d2ca7a171cc87e9410fb8b82c6a73c3 over stable v1.0.77. Spell data groups use game build 1.60.1.71427 and hotfix push 115123. Seven groups change their build metadata without changing spell records. Warrior Enrage gains its crit damage rank values and three-second replacement rule. Mind Control and Subjugate Demon gain label 7691. Other class implementations remain excluded from the Ret engine. Paladin spell records, main and leftover databases, gear IDs, item stats, proc rates and protocols are unchanged. Keep existing bindings and database encodings. Preserve combined stable and merged checks, verified gear, equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta90 includes stable v1.0.78 at 18adf0206d2ca7a171cc87e9410fb8b82c6a73c3 and official merged source 9c01b568b634df751c4a1dd911eedc00355416cb. Merged #1652 changes the upstream website unit test pools, setup and tooltip test assertions. GuildSim does not use that website test runner. Combat source, item databases, proc rates and protocols are unchanged from beta89. Keep existing bindings and native database encodings. Preserve all verified gear, combined stable and merged checks, equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta91 incorporates official merged source 2068e40f1e8e2443d5dcbc74f59ced201dc078c0 over stable v1.0.78. Merged #1651 corrects the upstream website casts tooltip Hit percentage to exclude blocked hits and crushing blows when those have separate rows. GuildSim does not use that website results tooltip. Combat source, item databases, proc rates and protocols are unchanged from beta90. Keep existing bindings and native database encodings. Preserve all verified gear, combined stable and merged checks, equal enchants, exhaustive viable catalogue, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta92 includes stable v1.0.79 and official merged database update #1656 at f160304ac5bb9f13db0379b8722d0a60591a0082. Adds Demonhide Harness (278608) and Hood of Fractured Halls (278972). Both are level-60 leather items at item level 72. Their acquisition sources and availability remain unverified. Existing equipment records, combat source, spell data and proc rates are unchanged. Protocols are identical, so generated bindings are retained. Preserve all verified gear, equal slot enchants, full viable catalogue comparisons, uncertainty labels, personal settings and caches. Stage until idle without interrupting active comparisons.


Beta93 promotes the already incorporated official source f160304ac5bb9f13db0379b8722d0a60591a0082 to stable WoWSims v1.0.80. Actual, merged and stable source pins agree. No source, item, stat, proc-rate, combat model or protocol changes from beta92. Demonhide Harness and Hood of Fractured Halls remain included with unverified acquisition sources. Keep existing bindings and database encodings. Preserve verified gear, equal slot enchants, full viable catalogue comparisons, uncertainty labels, personal settings and caches. Stage until idle without interrupting active comparisons.


Beta94 speeds up full catalogue comparisons with direct paired native trials. Every viable item receives at least 12,500 trials against the same seeded baseline. Close gains retain statistical uncertainty. Independent candidate caches survive catalogue reordering and additions. The baseline is reused across batches. Full runs skip preliminary screening passes because every candidate receives final native trials. Native combat rules and item records are unchanged from beta93. Preserve equal slot enchants, all viable gear and weapons, personal scenarios, target setups, fishing exclusions and prior caches.


Beta95 incorporates official Rogue presets and rotation options from merged #1659. Regenerate bindings for the additive Rogue use_slice_and_dice field. Ret combat source, item databases, proc rates and shared protocols are unchanged. Preserve beta94 direct paired comparisons and all viable catalogue coverage. Validated Ret-compatible native updates retain their previous cache identity through hash-checked local identity snapshots. Unreviewed or changed combat builds use their actual executable identity. Preserve equal enchants, uncertainty labels, personal settings and caches. Stage until idle without interrupting active comparisons.


Beta96 incorporates official merged website preset highlighting correction #1657 at cbb6c8e1682a2672a1671737f3ca3d94dba8195c over stable v1.0.80. A website build preset is active only when every category it defines matches, including talents, item swaps and weapon-adjusted consumables. GuildSim does not use that website picker. Ret combat source, item data, proc rates and protocols are unchanged from beta95. Keep existing bindings, database encodings and reviewed native cache identities. Preserve direct paired comparisons, the 12,500-trial floor, full viable catalogue coverage, equal enchants, uncertainty labels, personal settings and history. Stage until idle without interrupting active comparisons.


Beta97 includes official stable WoWSims v1.0.81 at 3889c9aa527ca6f21df97595e768053731debcf1. Merged Rogue preset tuning #1661 adds Combat Adrenaline Rush and Venom gear choices, updates Rogue talent and Slice and Dice defaults, and selects Elemental Sharpening Stone in Rogue presets. These website presets do not change personal Ret settings. Ret combat source, equipment records, proc rates and all protocol bytes are identical to beta96. Retain existing bindings, native database encodings and reviewed cache identities. Preserve direct paired comparisons, the 12,500-trial floor, full viable catalogue coverage, equal enchants, uncertainty labels, personal settings and history. Stage until idle without interrupting active comparisons.


Beta98 incorporates official merged item refresh #1663 and channel-start log correction #1650 at 0d3986d4fe59356b75a4ac97e014d219b77bd175 over stable v1.0.81. Six equipment IDs are added: Pit Lord Pauldrons, Felclaw Gauntlets, Mooncrusher Handguards, Darklash Girdle, Doomseer Breastplate and Felbrand. The five armor pieces enter the viable Ret catalogue. Felbrand is a main-hand sword and stays excluded. Acquisition sources remain unverified. Existing main items, proc rates, combat spell data and protocols are unchanged. Two cosmetic Winter Hats lose their armor classification. Channel starts receive clearer log text without changing damage, metrics or procs. Keep existing bindings. Review native cache compatibility against unchanged existing item records and exact paired results. Preserve full viable catalogue coverage, equal enchants, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta99 incorporates official merged pre-pull validation #1654, collapsible website presets #1658 and local game-file icons #1662 at a7632f1946742040eb8ef964b91002042075fa55 over stable v1.0.81. ComputeStats executes its validation pre-pull up to time zero and returns cast-failure warnings on the last executed action. Failures show their time before the pull and log correctly. Simulation cast rules, item data, spell data, proc rates and protocols are unchanged. The website preset and icon changes do not alter personal Ret settings. Retain existing bindings and the five new armor candidates from beta98. Review cache compatibility using exact paired native results. Preserve equal enchants, the 12,500-trial floor, full viable catalogue coverage, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta100 promotes the already incorporated source to stable WoWSims v1.0.82 at a7632f1946742040eb8ef964b91002042075fa55 and includes merged raid-loot sources #1664 at 90ac6342980a6248278ad1833b285864d84d47f9. Four existing items gain acquisition routes. Valdrus Blackthorne drops Cloak of Wild Majesty. Council of Thorns drops Footpads of the Sisterhood. Darlissa drops Waistguard of Hidden Splendor and Darlissa's Embrace. Darlissa gains her NPC entry for the Barrow Deeps. No new item IDs, stats, proc rates, combat source or protocols changed from beta99. Retain existing bindings and all five beta98 armor additions. Preserve reviewed cache identities, equal enchants, full viable catalogue coverage, the 12,500-trial floor, uncertainty labels and personal settings. Stage until idle without interrupting active comparisons.


Beta101 promotes already incorporated official source 90ac6342980a6248278ad1833b285864d84d47f9 to stable WoWSims v1.0.83. Actual, merged and stable source pins agree. The four raid-loot source additions from beta100 remain included. No new source, gear IDs, stats, proc rates, combat rules or protocols changed. Retain existing bindings, native database encodings and reviewed cache identities. Preserve the five beta98 armor additions, equal slot enchants, the 12,500-trial floor, full viable catalogue coverage, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta102 incorporates official merged pre-pull potion picker #1665 at b5a16fa7d8f154067a53ccdb80f39df89bb38708 over stable v1.0.83. Potions from the selected consumes appear as named choices in the website pre-pull editor. Selected Potion and Selected Conjured conditions are also offered there. The EncounterOnly flag is a UI metadata hint and is not enforced by the native simulator. Damage, potion cooldown rules, item data, spell data, proc rates and protocols are unchanged. Personal rotation and consumables remain unchanged. Retain existing bindings and reviewed cache identities after exact paired native checks. Preserve all verified gear and raid sources, equal enchants, the 12,500-trial floor, full viable catalogue coverage, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta103 includes official stable WoWSims v1.0.84 at 15200dc6acaec234ca978098850582faa958461f. Actual, merged and stable pins agree. Merged #1666 changes the Elemental Shaman default chest, gloves and first ring, with its expected results. The pre-pull potion editor metadata already shipped in beta102 remains included. Ret combat source, gear records, spell data, proc rates and protocols are unchanged. Personal Ret gear, rotation and consumables stay unchanged. Retain existing bindings, database encodings and reviewed cache identities. Preserve all verified raid gear and sources, equal slot enchants, the 12,500-trial floor, full viable catalogue coverage, uncertainty labels, personal setup and reusable caches. Stage until idle without interrupting active comparisons.


Beta104 incorporates official merged item refresh #1667 and Shaman totems #1526 at 8b26196518ab4d888a8b20c4d87b4197248113eb over stable v1.0.84. Adds Grips of Tortured Worlds, Dreadbound Sabatons and Defiance Waistcord to the viable Ret catalogue. All three are item level 72 and their acquisition sources remain unverified. Existing equipment stats and proc rates are unchanged. Five Shaman spell icons and Shaman totems and relic effects are included upstream. Shared periodic healing is factored into an equivalent helper, including Skullforge Reaver healing. An additive modifier-order helper serves Shaman Grounding Totem and is not called by Ret. No protocol changes. Preserve existing bindings and review native cache compatibility through exact paired results. Preserve full viable gear and two-handed weapon coverage, equal enchants, the 12,500-trial floor, uncertainty labels, personal setup and caches. Stage until idle without interrupting active comparisons.


Beta105 includes stable WoWSims v1.0.85 and official merged item refresh #1671 at 54f80cbaf46dabe8b8de3996c18b115d1caf0a3c. Adds Pauldrons of Shattered Summits and Right Tusk of Umbrinoth. Both are level-60 epics at item level 72 with unverified acquisition sources. The shoulder mountain-area Strength bonus remains unimplemented upstream. The trinket demon-only Shadowflame proc has no verified rate and remains unimplemented. Preserve partial-model labels and suppress confirmed-upgrade arrows for these incomplete comparisons. Existing item records and proc rates are unchanged. Four new spell records describe these effects but do not register combat implementations. Rogue website presets and the Protection Paladin Holy Shock preset are unrelated to personal Ret settings. Protocols are identical. Retain bindings and review cache compatibility using exact paired native results. Preserve all verified gear, equal slot enchants, the 12,500-trial floor, full viable catalogue coverage, uncertainty labels, personal settings and reusable caches. Stage until idle without interrupting comparisons.


Beta106 incorporates merged hotfix #1673 and area-stat correction #1672 over stable WoWSims v1.0.85. Pauldrons of Shattered Summits gains its conditional 6 Strength in Mountainous areas. Its missing-effect warning is removed. Priest and Druid Royal Seals gain conditional Spirit and remain excluded from Ret. Quel Shalla, the Perfect Darkness enters the database as a one-handed sword with an unimplemented proc and stays excluded from the two-handed Ret catalogue. Mage spell-mask corrections stay outside the Ret class implementation. Existing base item stats and proc rates are unchanged. Protocols are identical. Keep bindings. Reviewed cache identities remain usable for unspecified-area setups only. Configured area setups use the actual new engine identity to prevent reuse of incomplete area bonuses. Preserve all verified gear, equal enchants, full viable catalogue coverage, 12,500 native trials, uncertainty labels, personal choices and history. Stage until idle without interrupting active comparisons.


Beta107 promotes the incorporated source to stable WoWSims v1.0.86 and adds official merged item refresh #1675. Five item-level 72 candidates enter the viable Ret catalogue: Drape of the Black March, Legion Commander Mantle, Fallen World Girdle, Warhide Vest and Left Tusk of Umbrinoth. Acquisition sources remain unverified. Left Tusk has a demon-only harmful-spell Shadowflame proc with no verified rate. Keep its missing-effect warning and suppress confirmed-upgrade arrows for its partial model. Existing equipment records, proc rates and combat implementations are unchanged. One new trigger spell record has no registered proc implementation. The shoulder Mountainous bonus correction and area-aware cache safeguards remain active. Protocols are identical. Keep existing bindings and reviewed cache identities for unspecified-area setups. Preserve all verified gear, equal enchants, full viable catalogue coverage, 12,500 native trials, uncertainty labels, personal choices and history. Stage until idle without interrupting active comparisons.


Beta108 includes stable WoWSims v1.0.87 and official merged database #1676 for game build 1.60.1.71542, hotfix push 115195. The current upstream database removes 12 previously unverified candidates, including both Tusks, Pauldrons of Shattered Summits and the five recent beta107 additions. Remove these from current catalogue comparisons while preserving historical results and prior builds. This does not establish permanent in-game unavailability. Three Priest, Shaman and Druid staves receive higher item levels and remain excluded from Ret. No new gear IDs or proc-rate measurements. Existing retained Ret item records and combat implementations are unchanged. Five removed spell records belonged to the removed shoulder and Tusks. Protocols are identical. Keep bindings. Preserve reviewed cache identity only for unspecified-area setups without removed item IDs in their inputs. Use actual engine identity otherwise. Preserve all verified gear, equal enchants, full viable catalogue coverage, 12,500 trials, uncertainty labels, personal choices and history. Activate through the idle helper and keep manual reload.


Beta109 includes stable WoWSims v1.0.88 and official merged refresh #1677 for build 1.60.1.71542. The latest official database restores the 12 entries absent in beta108, with records identical to beta107. They re-enter the current viable Ret catalogue with unverified acquisition sources. Both Tusks retain missing-proc warnings and their shared one-item limit. The shoulder retains its conditional Mountainous Strength bonus. Pit Lord Pauldrons and Deepburn Mantle leave the current upstream database. Preserve historical results and avoid inferring permanent in-game availability from database presence. Retained equipment records and proc rates are unchanged. Fourteen consumable spell records gain attribute word 2 bit 0x100. Native attribute readers do not use that bit, and effects and values are unchanged. Five restored spell records describe the shoulder and Tusks. Protocols are identical. Keep bindings and hash-reviewed cache reuse for unspecified areas without the two removed item IDs. Preserve all verified gear, full viable catalogue coverage, equal enchants, 12,500 native trials, uncertainty labels, personal choices and history. Install through the idle helper and keep manual reload.


Beta110 promotes already incorporated official source 50a41dde69561c2b34c49141a60b592b0ccd10bb to stable WoWSims v1.0.89. Actual, merged and stable source pins agree. No new source, gear, stats, proc rates, combat rules or protocols changed from beta109. Both Tusks retain missing-proc warnings and their shared limit. Preserve restored gear, exclusions, equal enchants, full viable catalogue, minimum 12,500 native trials, uncertainty, conditional-area cache guards, personal setup and caches. Install when idle; manual /reload.


Beta111 incorporates official merged updates #1678, #1680 and #1682 over stable WoWSims v1.0.89. Twelve existing items gain raid sources: four from Valdrus Blackthorne in Hyjal and eight from Darlissa in Barrow Deeps. No item IDs, stats or proc rates changed. Six Tier 1 creature-type 4-piece bonuses gain 36 ranged attack power, including Justice against Undead; their melee attack power remains unchanged. Forty-eight long buff spells gain attribute word 2 bit 0x100, which native readers do not use. Warrior Fury preset changes do not affect Ret. Protocols are identical. Preserve missing-proc warnings, full viable catalogue, equal enchants, minimum 12,500 native trials, conditional cache guards and personal setup. Verify native paired results before reusing caches. Install when idle; manual /reload.


Beta112 incorporates official merged Blackblade of Shahram update #1684 over stable WoWSims v1.0.89. Shahram spell selection changes from 35/25/10/10/10/10 to 34/25/11/10/10/10 percent for Flames, Will, Might, Blessing, Fist and Curse. The summon rate stays measured 1 PPM. Selection weights remain observed, supported by 21,475 logged picks. No item database or protocol changes. Refresh Blackblade comparisons while reusing reviewed unaffected candidates. Keep baseline cache isolation when Blackblade is in the setup, equal enchants, all viable gear and two-handed weapons, minimum 12,500 native trials, uncertainty, sources and personal settings. Install when idle; manual /reload.


Beta113 includes stable WoWSims v1.0.90 and official merged Buriza-Do Kyanon update #1674. The final observed proc rate is 3.0 PPM, despite the older 3.25 PPM pull-request title. Buriza gains its Frost spike model, Serpent Sting landing trigger, spell miss reduced by ranged hit, ranged crit and two-enemy return bounce. This ranged weapon remains excluded from Paladin gear. Shared outcome helpers retain existing Ret hit and crit calculations. No new gear IDs or protocols. Preserve Blackblade selection weights and itemModelRevisions, reviewed cache guards, equal enchants, full viable Ret catalogue, minimum 12,500 native trials, uncertainty and personal setup. Install when idle; manual /reload.


Beta114 incorporates official merged proc-rate display update #1688 over stable WoWSims v1.0.90. ProcRate gains additive ICD, spell IDs and target/area factor fields. Regenerate Go protobuf bindings. Item, enchant and set metadata now describe rates the simulator already rolls, including Hand of Justice at 1 percent with 2-second ICD and triple chance against Dwarves. No new gear IDs, item stats, combat spell data or native proc mechanics change. SIML adds the Buriza-Do Spike name. Preserve Blackblade model revisions, all cache guards, full viable Ret catalogue, equal enchants, minimum 12,500 native trials, uncertainty and personal setup. Verify exact native results before reusing caches. Install when idle; manual /reload.


Beta116 limits automatic Ret equipment and two-handed weapon candidates to item level 60 or higher. Equipped items, explicit farming targets, queued comparisons and fixed reference items remain eligible below that floor. Every qualifying item keeps final native precision, equal enchants, selected ring placement and uncertainty labels. Reuse completed comparisons and retain historical caches. The sim engine remains the validated beta114 source at 87d2dfa9391172802892875b7555adf9679f7793. The beta115 protocol migration is archived locally and deferred, with its failed gate and rejected baseline change preserved. This release changes catalogue qualification only.


Beta117 integrates official WoWSims v1.0.139. Includes current raid/world gear and source corrections, observed Right Tusk of Umbrinoth Demon-only 1.75 PPM model, corrected weapon proc rates and conditional item stats. Shadow Oil, Frost Oil and Dragonbreath Chili no longer scale with spell power; Oil of Immolation resets melee swings. Preset consumes and phase-one Ret gear are refreshed without changing personal talents, gear or consumables. Protocol validation uses the actual installed schema and prior deployment version. Preserve minimum item level 60, retained exceptions, equal enchants, full qualified catalogue, selected ring slots, uncertainty labels and all historical caches. Broad native changes require new comparison identities.


Beta118 incorporates official merged raid-source correction #1811 over stable v1.0.139: Worldbreaker Belt is confirmed to drop from Umbrinoth in the Barrow Deeps. No new gear IDs, stat changes, proc changes, rotation changes or protocol changes. Preserve all personal setup and full qualified catalogue choices. Reviewed native cache compatibility retains existing results; rebuild published headers with the current source provenance. Install only when the active comparisons are idle and retain manual /reload.


Beta119 promotes stable WoWSims v1.0.140 and incorporates official merged Quel'Shalla model #1812. The one-handed sword now has an observed 2 PPM Avatar of Vengeance model, based on one warrior; the rate remains provisional. No new gear, item stats, protocols or Ret two-handed mechanics changed. Preserve all qualified Ret results with native runtime proof and exclude item 276786 from old cache compatibility. Keep item level 60, retained exceptions, equal enchants, fishing exclusions, reference trinkets and personal choices. Wait for active comparisons before installation; use manual /reload.


Beta120 incorporates official merged database refresh #1814 for game build 1.60.1.71619, hotfixes as of December 25, over stable WoWSims v1.0.140. Adds Scarlet Judge's Mace (284072) and its Scarlet Judge drop source in Western Plaguelands. This is an item-level 62 one-handed mace, outside the two-handed Ret weapon catalogue. Existing item stats, proc models, native mechanics and protocols are unchanged. Preserve the observed Quel'Shalla model and its cache exclusion, all qualified Ret results, item level 60, retained exceptions, equal enchants, fishing exclusions, fixed references and personal choices. Install only when comparisons are idle; use manual /reload.


Beta121 promotes the already incorporated database to stable WoWSims v1.0.141 and includes merged consumable-picker clarity #1808 and development gate improvements #1813. The website shows which elixir or scroll stats are overwritten by buffs and other picks. Local gate memory use and test caching improve; SIML name collection merges incrementally. No item records, proc rates, rotation or combat rules changed from beta120. Personal Ret results remain reusable after exact native comparison proof. Preserve the Quel'Shalla cache exclusion, qualified item-level 60 catalogue with explicit exceptions, equal enchants, fishing exclusions, fixed references and personal setup. Install through the idle helper and use manual /reload.


Beta122 promotes already incorporated official source 1d3843a622ae1e580ffb50e8970e0f451e6d63bb to stable WoWSims v1.0.142. Actual, merged and stable source pins agree. No new source, item records, stats, proc rates, rotation, combat rules or protocol changes. Preserve existing bindings and reviewed native cache identities after rebuilding and verifying identical executable bytes. Keep item level 60 with retained exceptions, the full qualified Ret catalogue, equal enchants, fishing exclusions, fixed references, uncertainty labels and personal setup. Install through the idle helper; manual /reload.


Beta123 includes official merged Priest shielding metrics #1618 at 44b93251ed00ea124a97bd594558ca24acac310a over stable WoWSims v1.0.142. Power Word: Shield and Divine Aegis credit each shield's whole strength, including replacement over an unused shield. The shared RecordShielding change is a comment only. Priest implementations remain outside the Ret-only executables. No item records, stats, proc rates, Ret mechanics or protocols changed. Preserve reviewed native cache identities after exact paired-result proof, the Quel'Shalla exclusion, item-level 60 qualification with explicit exceptions, equal enchants, fishing exclusions, fixed references, full qualified catalogue and personal setup. Activate through the idle helper; manual /reload.


Beta124 promotes the incorporated Priest metrics source to stable WoWSims v1.0.143 and adds official merged release-version calculation #1815 and website spinner clipping #1816 at 25155f9f77286e968fb11f8e8ad091abaed2f303. These upstream workflow and website changes are outside the GuildSim helper runtime. Native source, item records, stats, proc rates, Ret combat rules and protocols are unchanged from beta123. Rebuild and verify all three native executables are byte-identical; retain reviewed cache identities and changed-item exclusions. Preserve the complete qualified item-level 60 Ret catalogue with explicit exceptions, equal enchants, fishing exclusions, fixed references, uncertainty labels and personal setup. Install when idle; manual /reload.


Beta125 incorporates official merged weapon-rate sweep #1817 at aaab45686800cf22222f410ebe2aac91eb89aa3e over stable WoWSims v1.0.143. Teebu's Blazing Longsword (1728), a one-handed weapon outside the two-handed Ret catalogue, changes from observed 1.9 to 1.95 PPM. A larger Claymore of Two Moons count supports its existing observed 1.95 PPM and independent outcome selection; its simulation model is unchanged. No new gear IDs, other stats, Ret two-handed mechanics or protocols changed. Assign Teebu a new item model revision and exclude it from old native cache identity, retaining the existing Quel'Shalla exclusion. Preserve exact matching Ret comparisons, full qualified item-level 60 coverage with explicit exceptions, equal enchants, fishing exclusions, fixed references, uncertainty labels and personal setup. Install when idle; manual /reload.


Beta126 incorporates official merged Mage Ignite self-damage fix #1818 at 6151e2f41c3d85849bb5795e3d9aa439cd7d6bab over stable WoWSims v1.0.143. Fire Mage Ignite now triggers only against opponents, avoiding a Goblin Sapper Charge self-hit crash. Native and web error reports group aura-limit crashes consistently. Mage implementations remain excluded from Ret executables. No item records, stats, proc rates, Ret combat rules or protocols changed. Preserve reviewed native cache identities after exact paired-result proof, both Teebu and Quel'Shalla item-model revisions and cache exclusions, full qualified item-level 60 catalogue with explicit exceptions, equal enchants, fishing exclusions, fixed references, uncertainty labels and personal setup. Install when idle; manual /reload.


Beta127 promotes already incorporated official source 6151e2f41c3d85849bb5795e3d9aa439cd7d6bab to stable WoWSims v1.0.144. Actual, merged and stable source pins agree. No new source, item records, stats, proc rates, rotation, combat rules or protocol changes from beta126. Rebuild and verify all three native executables are byte-identical, retaining reviewed native cache identities and both Teebu and Quel Shalla exclusions. Preserve full qualified item-level 60 coverage with explicit exceptions, equal enchants, fishing exclusions, fixed references, uncertainty labels and personal setup. Install through the idle helper; manual /reload.


Beta128 incorporates official merged Stalvan's Reaper rate correction #1819 at 9cb908d22f83f4f351e417b5a84036f649efa7d7 over stable WoWSims v1.0.144. Item 934 changes from measured 1.25 to 1.95 PPM after excluding hits blocked by stronger class attack-power debuffs, supported by 1,470 procs on 15,708 rolling hits. This item-level 37 one-handed axe remains outside the qualified two-handed Ret catalogue. The change updates database proc metadata; it adds no combat implementation or new items. No Ret combat rules, other stats or protocols changed. Preserve partial-model labels, assign a Stalvan item-model revision and exclude it from prior native cache identity alongside Teebu and Quel'Shalla. Preserve full qualified item-level 60 coverage with explicit exceptions, equal enchants, fishing exclusions, fixed references, uncertainty labels and personal setup. Install when idle; manual /reload.


Beta129 promotes already incorporated official source 9cb908d22f83f4f351e417b5a84036f649efa7d7 to stable WoWSims v1.0.145. Actual, merged and stable source pins agree. No new source, gear, stats, proc rates, rotation, combat rules or protocol changes from beta128. Stalvan proc metadata and its missing-effect warning remain as reviewed. Rebuild and verify all three native executables are byte-identical, retaining reviewed cache identities and Stalvan, Teebu and Quel Shalla exclusions and model revisions. Preserve full qualified item-level 60 coverage with explicit exceptions, equal enchants, fishing exclusions, fixed references, uncertainty labels and personal setup. Install through the idle helper; manual /reload.


Beta130 incorporates official merged pet inheritance #1820 and set-bonus rates #1821 at f93a49063371fca6ffd103c916e86085a5de4e9d over stable WoWSims v1.0.145. Hunter tamed pets and Warlock demons inherit owner haste rating; these class implementations remain excluded from Ret executables and shared core pet logic is unchanged. Rotmender's Raiment gains its measured 1.6 cast-time PPM five-piece healing-over-time implementation with a two-second cooldown; its missing-effect warning is removed. Embrace of the Viper gains measured 0.95 PPM evidence but its stun remains unimplemented and labeled. Matron's Call reuses an equivalent heal-landing helper. No new item IDs, equipment stats, Ret damage rules or protocols changed. Give all five Rotmender pieces a new model revision and exclude them from reviewed native cache identity, retaining Stalvan, Teebu and Quel'Shalla revisions and exclusions. Verify unchanged Ret paired results and changed-set cache isolation. Preserve full qualified item-level 60 coverage with explicit exceptions, equal enchants, fishing exclusions, fixed references, uncertainty labels and personal setup. Install when idle; manual /reload.


Beta131 promotes already incorporated official source f93a49063371fca6ffd103c916e86085a5de4e9d to stable WoWSims v1.0.146. Actual, merged and stable source pins agree. No new source, gear, stats, proc rates, Ret combat rules or protocols from beta130. Retain the reviewed Rotmender healing implementation, Viper stun warning and excluded Hunter/Warlock pet changes. All three rebuilt native executables remain byte-identical. Preserve all model revisions and eight changed-item cache exclusions, full qualified item-level 60 coverage with explicit exceptions, equal enchants, fishing exclusions, fixed references, uncertainty labels, reusable results and personal setup. Install through the idle helper; manual /reload.


Beta132 incorporates official merged healing-proc correction #1822 at a04b1478e8bd6305b8d318d51195fcb369f7fe2c over stable WoWSims v1.0.146. Matron's Call changes from observed 3.75 to measured 4.65 cast-time PPM, based on 89 wearers. A heal that lands at once and over time rolls once. Penance heal bolts now expose their launch to Matron and Rotmender; its channel start rolls Matron but not Rotmender. Priest implementation remains excluded from Ret executables. Shared core changes are comments only. No new gear, equipment stats, Ret damage rules or protocols changed. Give Matron 278551 a new model revision and baseline exclusion, and advance all five Rotmender model revisions while retaining their exclusions and all previous safeguards. Verify unchanged Ret paired results and both changed-model cache cases. Preserve full qualified item-level 60 coverage with explicit exceptions, equal enchants, fishing exclusions, fixed references, uncertainty labels, personal setup and reusable results. Install when idle; manual /reload.

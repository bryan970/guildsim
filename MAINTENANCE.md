# Automatic local release maintenance

The user authorized hourly maintenance of this personal Ret suite: detect new stable WoWSims releases and new commits merged into the official master branch, review the changes, build and validate a compatible GuildSim release, publish it to bryan970/guildsim, and let the helper install it when comparisons are idle. This supersedes the earlier manual-install preference for this user. Other users retain their own auto-install setting.

Run `python maintenance.py` from this source folder. It reads public release metadata only. If updateNeeded, packagePending and localActivationPending are all false, finish without changing source or builds. If a prepared candidate has not been published, resume and validate that candidate instead of losing the pending work or blindly bumping another version. If the published package is current but local activation is pending, verify and stage that existing signed package; do not rebuild it. A changed pinned tag is an error for investigation, not permission to silently replace installed bytes.

When an update exists:

1. Read the official release notes and compare from the pinned engine commit. Resolve the exact stable release commit. Record the Ret-relevant mechanics, item/proc and database changes; distinguish irrelevant class changes. Take a local snapshot of personal scenario, target definitions, reference trinkets and pools. Never put personal data in public release assets or source.
2. Preserve the current engine/upstream in a uniquely named sibling under engine after checking both resolved paths are inside engine. Extract the official archive into a fresh staging folder with safe path checks. Read applicable upstream instructions. Regenerate Go bindings with the existing protoc and protoc-gen-go tools whenever any protocol changed; retain generated bindings only after confirming protocols are identical. Do not alter upstream mechanics to make tests pass.
3. Bump GuildSim to the next unused beta version. Update helper.py engine tag/commit, addon TOC, public provenance, BUILD/README and release notice pins. Refresh the public Ret resources listed in BUILD.md. Keep the Ret-only entry points, fishing exclusions, selected ring-slot results, confirmed-upgrade default, uncertainty handling and personal settings.
4. Follow BUILD.md: rebuild all three Ret executables, prepare defaults and public data, run the complete Python test suite and Ret adapter Go tests, and relevant upstream regression tests. Verify native dependency graphs do not import other class implementations. Compare the old and new engine with identical private captured inputs when useful for explaining a model change.
5. Build the frozen helper with Tcl/Tk included, assemble and sign using release.py, and build the setup executable with the public key. The private release.ed25519 key must never be read, printed, copied, uploaded or committed. Only the existing local signing tool may use it. Validate six native/portable race smoke checks, frozen GUI construction, an isolated public frozen Ret task and clean installer extraction. Verify archive hashes and privacy before publishing. If checks fail, retain the installed release and record the failure.
6. Publish source only to bryan970/guildsim. Read the current main head and use a leased update so concurrent changes are preserved. Never upload engine snapshots, personal exports/state, build caches or signing material. Create a new immutable release with clear notes and the four assets listed in BUILD.md, selected as Latest. If connector tools cannot upload assets, use the existing signed-in GitHub browser editor in the background. Authentication or CAPTCHA requiring a person remains a blocker; never bypass it.
7. Verify public asset digests and signed update metadata match the validated local files. The installed helper checks hourly and, when auto_install_updates is enabled, downloads and verifies signed packages, waits for idle comparisons, installs reload-compatible updates, and refreshes the whole viable Ret catalog. Existing activation checks defer structural addon changes. Never run a second writer against a busy character workspace. Preserve full-catalog snapshots and caches; every normal sim run must cover the entire viable Ret catalog. Do not restore focused-only runs or a separate optional full-catalog pass.
8. Verify the active version, startup handshake, engine provenance, full-catalog result freshness and preserved personal choices. Record the model/helper diff and validation in this chat's outputs. The player still types /reload; never automate game input. No computer reboot is required.

The hourly Codex automation runs locally while the computer and Codex are available. The helper starts with Windows and performs hourly package checks independently. A newer upstream release may briefly precede its tested package. An unsuccessful build must not activate.

ENGINE_COMMIT identifies the actual source and ENGINE_MERGED_COMMIT the incorporated official master commit. ENGINE_RELEASE_COMMIT identifies the stable tag beneath those merged changes. Update each pin deliberately. A merged change requires inspection and a tested signed package even when the stable tag is unchanged. Open proposals never activate automatically.

Beta41 incorporates official merged source d52dd5aa61a8e0c0cae9e9b5151ced901159592f, including database #1525 and Heroism #1527. The records originally verified from proposal #1522 are now official upstream records. Keep all of them on future updates. The overlay file is empty; regenerate both public formats through engine/overlaydb when applying a future overlay.


Refresh every provenance field on a release: upstream_commit, merged_commit, release_tag, release_url, base_release_commit and guildRelease. The stable release commit can differ from the merged source commit. Compare protocol bytes against the actual prior source snapshot before deciding whether to regenerate bindings.

When a new source revision builds byte-identical native engines, old per-candidate simulations remain reusable. Rebuild published comparison payloads with current engine provenance. Their engineCommit must match the installed addon, or the addon correctly marks them stale. Include cached upgrades in the frozen public workflow checks.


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

Preserve the user-authorized verified hotfix changes from proposal #1582 until official upstream includes them. This includes corrected ItemSparse data, weapon speeds, the three spell-store effect changes and the hotfix-ordering fix. Compare exact data before replacing it on future updates. Do not adopt unrelated open proposals.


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

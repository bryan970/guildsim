# Maintainer release build

Guildmates use the installer. These tools are only needed to build a release.

Use Windows x64, Python 3.13, PyInstaller 6.22.3 and Go 1.27.4. The engine source is pinned to WoWSims Forever `ae664d38332490feef0559be07502ca722ab9455` (v1.0.37 plus merged December 10 models and user-requested verified database proposal #1522). Place its checkout at `engine/upstream`, and the official WowSimsExporter package at `bundle/addons/WowSimsExporter`. Keep their licenses. The three native entry points register Retribution and shared item effects only. Upstream spell implementations are unchanged.

Build native executables from the `engine` directory:

```powershell
go build -trimpath -buildvcs=false -ldflags="-s -w" -tags=with_db -o ../bundle/guildsim-engine.exe .
go build -trimpath -buildvcs=false -ldflags="-s -w" -tags=with_db -o ../bundle/ret-engine/retlocal.exe ./ret
go build -trimpath -buildvcs=false -ldflags="-s -w" -tags=with_db -o ../bundle/ret-engine/retbulk.exe ./bulk
```

Copy public upstream resources into `bundle/ret-engine/vendor/forever-master`: `assets/database`, `proto`, `ui/specs/paladin/retribution`, `ui/sim/constants`, and `sim/common/forever/stat_bonus_cds_auto_gen.go`. Copy the GuildSim addon templates into `bundle/ret-engine/addon`. Do not copy personal configuration, outputs, exports or account directories.

Generate `bundle/defaults.json` with `guildsim-engine.exe --prepare engine/upstream --defaults bundle/defaults.json`, run `prepare_bundle.py`, and copy `pipeline` to `bundle/pipeline`. Pipeline code remains editable source but its imports must also be included in the frozen helper so all standard-library binary dependencies are bundled.

The signing private key is stored only on the release maintainer's machine under the ignored `signing` directory. Never commit it, upload it, put it in a release asset, or reuse a key from another project. The public key is in `RELEASE-PUBLIC-KEY.txt` and is embedded in the launcher and setup executable using the Go linker variable `guildsim/beta/trust.PublicKey`.

Build `signrelease` into the ignored `signing` folder. Build `launcher` as a Windows GUI executable into `bundle/GuildSim Launcher.exe`, with that public key. Package `helper.py` using PyInstaller `--windowed --onedir --paths pipeline`, adding every pipeline module as a hidden import. Place the result at `packaged/GuildSim Helper`.

Run the automated tests and native smoke checks. `release.py` assembles the archive, creates the signed `update.json` and `update.json.sig`, and copies the authenticated payload into `engine/setup`. Build `setup` as a Windows GUI executable with the same public key to produce **GuildSim-Setup.exe**. The installer supports `--extract-to <folder>` for clean extraction tests without touching startup settings or the live game.

Before publishing, test the frozen helper with `--self-test --gui-smoke --report <file>`, run a frozen Ret task against a temporary game directory, verify signature rejection and corrupted-download recovery, and scan all release files for private data. Do not publish build caches, local fixture exports, signing material, or personal saved variables.

Publish these assets to the dedicated `bryan970/guildsim` repository:

- `GuildSim-Setup.exe`
- The versioned Windows archive named in `update.json`
- `update.json`
- `update.json.sig`

The release must be selected as the latest release so the stable `/releases/latest/download/` URLs resolve. Its title and version clearly identify the beta. Bump the application/addon version for each published build; never silently replace an installed version with different bytes. Keep the preceding release available for recovery.

No other repositories, workflows or secrets are required for this distribution.

The optional `engine-release-watch.yml` workflow uses only this repository's built-in token with read access to contents and write access to issues. It checks public upstream release metadata daily and maintains a single upgrade issue. It never publishes a binary or accesses the release signing key. The helper independently checks upstream every hour; tested engine updates continue through the signed GuildSim release feed.

For tests, install Lupa (or set `GUILDSIM_QA_LIBS`) and run `python -m unittest test_beta test_ret_browser test_updates test_ret_runtime test_guild_review test_engine_watch test_weapon_catalog test_ret_only test_update_workflow test_reload_updates test_fishing_gear test_maintenance test_standalone`. From `engine`, run `go test -tags with_db ./ret`. The frozen self-test checks Paladin-only capabilities and all supported Ret races. Guild transport tests use mocked Ret clients; live two-player acceptance remains separate.

`notifications.py` is a required runtime module. Update tests prove metadata-only automatic checks, approval before activation, numeric version ordering, cache correctness across upgrades and notification deduplication. Visually verify the main window and Settings dialog before packaging.

GuildSim overlays: `engine/overlays/justice.json` contains four exact, verified public Justice tooltips. All three native entry points import this package. Before `prepare_bundle.py`, run from engine: `go run ./overlaydb --root ../bundle/ret-engine/vendor/forever-master/assets/database`. This merges the same missing records into both public JSON and protobuf binary. Existing upstream records take precedence. The source of each record is in `engine/overlays/provenance.json`.

`ENGINE_COMMIT` identifies the actual upstream source. `ENGINE_RELEASE_COMMIT` identifies the stable tag beneath the requested patches; update or remove that separate pin when changing the stable release.

Beta34 tracks merged upstream changes against 694f13b3920baf8084ceea7947a86520f9c90bbe. The actual source also includes verified item additions in proposal #1522. The empty overlay file is retained for future missing records; Justice now comes from upstream.

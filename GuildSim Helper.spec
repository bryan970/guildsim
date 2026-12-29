# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['helper.py'],
    pathex=['pipeline'],
    binaries=[],
    datas=[],
    hiddenimports=['addon_maintenance', 'all_sources', 'atomic_files', 'audit_candidates', 'browser_data', 'build_prebis', 'bulk_bridge', 'cap_target', 'catalog_health', 'catalog_items', 'catalog_report', 'catalog_weapons', 'effect_coverage', 'export_weapon_catalog', 'fight_library', 'fight_profiles', 'guild_runtime', 'guild_task', 'item_sims', 'lua_data', 'refresh_scope', 'run', 'sim_progress', 'smart_batch', 'smart_concurrency', 'target_weights', 'trinket_pairs', 'update_wowsims', 'ultra_bis', 'weapon_sims'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GuildSim Helper',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='GuildSim Helper',
)

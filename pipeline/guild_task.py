"""Run the existing full Ret workflow in one isolated character process."""
import json
import os
from pathlib import Path

def execute(workspace,full=False,target=False):
    os.environ['GUILDSIM_WORKSPACE']=str(Path(workspace).resolve())
    config=json.loads((Path(workspace)/'config.json').read_text(encoding='utf-8'))
    # Every entry point, including old installed configurations, uses the whole viable catalog.
    config.update(refresh_scope='all',item_catalog_mode='all',auto_full_catalog=False)
    os.environ['GUILDSIM_RACE']=config['character_race']
    import run,sim_progress,weapon_sims,item_sims,trinket_pairs,target_weights,refresh_scope
    import addon_maintenance,ultra_bis
    config=refresh_scope.catalog_config(config)
    addon_maintenance.reconcile(config)
    sim_progress.update('Checking character','Loading saved capture and native caches')
    run.run(config)
    ultra_bis.refresh(config)
    item_sims.refresh(config)
    weapon_sims.refresh(config)
    trinket_pairs.refresh(config)
    target_weights.refresh()
    sim_progress.update('Ready to reload','All results saved. Use /reload to load them.',state='ready')
    return 0

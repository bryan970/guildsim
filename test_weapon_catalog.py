import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'pipeline'))
import catalog_weapons as catalog
import refresh_scope
import weapon_sims

class WeaponCatalogTests(unittest.TestCase):
    def test_bulk_refinement_keeps_its_precision_floor_with_short_weight_runs(self):
        import bulk_bridge
        character={'id':'PUBLIC','name':'Public Fixture','race':'Human','class':'paladin','level':60,'talents':'','gear':{'items':[]}}
        scenario={'duration':180,'target_level':63,'target_gear':{'items':[]}}
        for count,expected in [(5000,10000),(20000,20000)]:
            source={'export':character,'request':{'raid':{'parties':[{'players':[{}]}]},'encounter':{'duration':180,'targets':[{'level':63}]},'simOptions':{'iterations':count,'precision':{'targetErrorPct':1}}}}
            request=bulk_bridge.make_request(source,character,scenario,[])
            self.assertEqual(request['baseRequest']['simOptions']['iterations'],expected)
            self.assertNotIn('precision',request['baseRequest']['simOptions'])
            self.assertEqual(source['request']['simOptions']['iterations'],count)
            self.assertIn('precision',source['request']['simOptions'])

    def test_native_export_null_professions_match_an_empty_list(self):
        import run
        character={'id':'PUBLIC','name':'Public Fixture','race':'Human','class':'paladin','level':60,'talents':'','gear':{'items':[]}}
        for mode in ('current','planning'):
            self.assertEqual(run.model_identity({**character,'professions':None},mode),run.model_identity({**character,'professions':[]},mode))
    def test_requested_weapon_reaches_catalog_selection_outside_default_phase(self):
        class Selected(Exception):pass
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'scenario.json').write_text('{}')
            gear={'items':[{} for _ in range(17)]};gear['items'][14]={'id':1}
            db={1:{'id':1,'handType':4,'weaponType':9,'phase':1},2:{'id':2,'handType':4,'weaponType':9,'phase':2}}
            def choose(database,equipment,requested):
                self.assertEqual(requested,[{'id':2}]);raise Selected()
            with patch.object(catalog,'BASE',root),patch('run.latest',return_value=({}, {'gear':gear})),patch.object(refresh_scope,'candidates',return_value=[{'id':2}]),patch.object(weapon_sims,'database',return_value=db),patch.object(weapon_sims,'candidates',side_effect=choose):
                with self.assertRaises(Selected):catalog.refresh({})
    def test_saved_weapon_queue_is_part_of_focused_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'GuildSimBeta.lua').write_text('GuildSimBetaDB={weaponQueue={PUBLIC={["2:0"]={id=2,randomSuffix=0}}}}')
            with patch('item_sims.planning_candidates',return_value=[]):
                selected=refresh_scope.candidates({'saved_variables':str(root/'WowSimsExporter.lua')},{'id':'PUBLIC','gear':{'items':[]}})
            self.assertIn({'id':2,'randomSuffix':0},selected)

class ItemSlotPayloadTests(unittest.TestCase):
    def test_compact_payload_preserves_per_slot_precision_and_deltas(self):
        import os
        if os.environ.get('GUILDSIM_QA_LIBS'):sys.path.insert(0,os.environ['GUILDSIM_QA_LIBS'])
        from lupa.lua51 import LuaRuntime
        import catalog_items
        first={'id':99,'randomSuffix':0,'enchant':0,'name':'Ring','dps':610,'delta':10,'inventorySlot':11,'replacedId':1,'iterations':12500,'meanError95':1,'provisional':False,'uncertain':False}
        second={**first,'dps':598,'delta':-2,'inventorySlot':12,'replacedId':2,'uncertain':True}
        payload={'items':{'99:0:0':{**first,'alternatives':[first,second]}},'names':{99:'Ring',1:'First',2:'Second'},'errors':{},'baselineDps':600}
        with patch.object(catalog_items,'database',return_value={}),patch('effect_coverage.catalog_metadata',return_value={'missingItemEffects':{}}),patch('browser_data.metadata',return_value={}),patch('browser_data.suffix_names',return_value={}):text=catalog_items.payload_text(payload)
        lua=LuaRuntime(unpack_returned_tuples=True);ns=lua.table();lua.execute(text,'GuildSimBeta',ns)
        row=ns['itemResults']['items']['99:0:0'].alternatives[2]
        self.assertEqual(row.inventorySlot,12);self.assertEqual(row.delta,-2);self.assertEqual(row.iterations,12500);self.assertTrue(row.uncertain)


class ExhaustiveCatalogTests(unittest.TestCase):
    def test_viability_keeps_offense_sets_effects_and_rejects_fishing(self):
        from gear_policy import viable_ret
        def gear(stats,**kw):return dict(type=6,scalingOptions={'0':{'stats':stats}},**kw)
        self.assertTrue(viable_ret(gear({'0':1})))
        self.assertTrue(viable_ret(gear({'3':10})))
        self.assertFalse(viable_ret(gear({'2':10,'35':20})))
        self.assertTrue(viable_ret(gear({'2':10},setName='Soulforge Armor')))
        self.assertTrue(viable_ret(gear({},itemEffects=[{'buffId':1}])))
        self.assertTrue(viable_ret(gear({},),7,{7:{'stats':[2]}}))
        self.assertFalse(viable_ret(gear({'0':50},name='Lucky Fishing Hat')))

    def test_current_raid_sources_and_onyxia_bracers_enter_full_catalog(self):
        import catalog_items,build_prebis,browser_data
        root=Path(__file__).parent/'bundle/ret-engine'
        with patch.object(build_prebis,'BASE',root),patch.object(catalog_items,'BASE',root):
            db=build_prebis.database();specs,_=catalog_items.candidates(db,{3,9})
        self.assertIn('278549:0:0',specs)
        bracers=db[278549]
        self.assertEqual(bracers['scalingOptions']['0']['stats']['0'],22)
        self.assertEqual(bracers['sources'][0]['drop']['zoneId'],2159)
        self.assertEqual(browser_data.availability(bracers,set())[0],'available')
        shown=browser_data.metadata(db,root)
        self.assertIn('Onyxia',shown[278549][4])

    def test_normal_task_promotes_legacy_quick_config_once_without_optional_second_pass(self):
        import guild_task,tempfile,sys,json
        from unittest.mock import Mock
        modules={n:Mock() for n in ('run','sim_progress','weapon_sims','item_sims','trinket_pairs','target_weights','refresh_scope','addon_maintenance')}
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'config.json').write_text(json.dumps({'character_race':'Human','refresh_scope':'quick'}))
            import os
            with patch.dict(sys.modules,modules),patch.dict(os.environ,{}):
                self.assertEqual(guild_task.execute(root,full=False),0)
            for name in ('weapon_sims','item_sims','trinket_pairs'):
                modules[name].refresh.assert_called_once()
                self.assertEqual(modules[name].refresh.call_args.args[0]['refresh_scope'],'all')

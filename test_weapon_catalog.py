import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'pipeline'))
import catalog_weapons as catalog
import refresh_scope
import weapon_sims

class WeaponCatalogTests(unittest.TestCase):
    def test_compatible_identity_requires_both_hashes_and_falls_back_safely(self):
        import run
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);engine=root/'retlocal.exe';engine.write_bytes(b'new engine')
            old=b'reviewed previous engine';digest=run.digest(old)
            cache=root/'cache-identities';cache.mkdir();(cache/(digest+'.bin')).write_bytes(old)
            provenance=root/'provenance.json'
            provenance.write_text(json.dumps({'nativeCacheCompatibility':{'retlocal.exe':{'identitySha256':digest,'executableSha256':run.digest(engine.read_bytes())}}}))
            self.assertEqual(run.native_bytes(engine),old)
            engine.write_bytes(b'different combat engine')
            self.assertEqual(run.native_bytes(engine),b'different combat engine')
            engine.write_bytes(b'new engine');(cache/(digest+'.bin')).write_bytes(b'corrupt identity')
            self.assertEqual(run.native_bytes(engine),b'new engine')
            (cache/(digest+'.bin')).unlink()
            self.assertEqual(run.native_bytes(engine),b'new engine')

    def test_paired_cache_reuses_candidates_after_regrouping_and_additions(self):
        import bulk_bridge
        character={'id':'PUBLIC','name':'Public Fixture','race':'Human','class':'paladin','level':60,'talents':'','gear':{'items':[]}}
        scenario={'duration':180,'target_level':63,'target_gear':{'items':[]}}
        source={'export':character,'request':{'raid':{'parties':[{'players':[{}]}]},'encounter':{'duration':180,'targets':[{'level':63}]},'simOptions':{'iterations':12500,'randomSeed':42}}}
        seen=[];baseline_paths=[]
        def engine(command,**kwargs):
            request=json.loads(Path(command[command.index('--request')+1]).read_text())
            seen.append([c['gear']['items'][0]['id'] for c in request['candidates']])
            baseline_paths.append(command[command.index('--baseline-cache')+1])
            raw={'baseline':{'dpsMetrics':{'avg':100}},'topResults':[{'candidateIndex':c['index'],'gear':c['gear'],'dpsMetrics':{'avg':101,'stdev':2,'aggregatorData':{'n':12500}},'pairedErrorToBaseline':0.1} for c in request['candidates']]}
            Path(command[command.index('--out')+1]).write_text(json.dumps(raw))
            from subprocess import CompletedProcess
            return CompletedProcess(command,0)
        def job(label,item):return {'label':label,'equipment':{'items':[{'id':item}]}}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'output').mkdir();(root/'output/result.json').write_text(json.dumps(source))
            with patch.object(bulk_bridge,'BASE',root),patch.object(bulk_bridge,'backend_identity',return_value='engine'),patch('sim_progress.engine',side_effect=engine):
                bulk_bridge.refine({},character,scenario,[job('a',1),job('b',2)],root/'first')
                rows=bulk_bridge.refine({},character,scenario,[job('renamed',2),job('new',3),job('a',1)],root/'second')
                self.assertEqual(seen,[[1,2],[3]])
                self.assertEqual(set(rows),{'renamed','new','a'})
                self.assertEqual(rows['renamed']['label'],'renamed')
                changed={**scenario,'target_gear':{'items':[{'id':99}]}}
                bulk_bridge.refine({},character,changed,[job('a',1)],root/'third')
                self.assertEqual(seen[-1],[1])
                provenance=root/'provenance.json'
                provenance.write_text(json.dumps({'itemModelRevisions':{'2':'first'}}))
                bulk_bridge.refine({},character,scenario,[job('a',1),job('b',2)],root/'revisions')
                self.assertEqual(seen[-1],[2])
                calls=len(seen)
                provenance.write_text(json.dumps({'itemModelRevisions':{'2':'second'}}))
                bulk_bridge.refine({},character,scenario,[job('a',1),job('b',2)],root/'revisions')
                self.assertEqual(len(seen),calls+1)
                self.assertEqual(seen[-1],[2])
                bulk_bridge.refine({},character,scenario,[job('a',1),job('b',2)],root/'revisions')
                self.assertEqual(len(seen),calls+1)
                old_baseline=baseline_paths[-1]
                provenance.write_text(json.dumps({'itemModelRevisions':{'99':'changed baseline'}}))
                bulk_bridge.refine({},character,changed,[job('a',1)],root/'third')
                self.assertEqual(seen[-1],[1])
                self.assertNotEqual(baseline_paths[-1],old_baseline)
                suffix_job=job('suffix',2)
                suffix_job['equipment']['items'][0]['randomSuffix']=7
                provenance.write_text(json.dumps({'itemModelRevisions':{'2:7':'first'}}))
                bulk_bridge.refine({},character,scenario,[job('a',1),suffix_job],root/'suffix')
                calls=len(seen)
                provenance.write_text(json.dumps({'itemModelRevisions':{'2:7':'second'}}))
                bulk_bridge.refine({},character,scenario,[job('a',1),suffix_job],root/'suffix')
                self.assertEqual(len(seen),calls+1)
                self.assertEqual(seen[-1],[2])

    def test_bulk_refinement_keeps_its_precision_floor_with_short_weight_runs(self):
        import bulk_bridge
        character={'id':'PUBLIC','name':'Public Fixture','race':'Human','class':'paladin','level':60,'talents':'','gear':{'items':[]}}
        scenario={'duration':180,'target_level':63,'target_gear':{'items':[]}}
        for count,expected in [(5000,12500),(20000,20000)]:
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
    def test_category_quantity_allows_two_artisan_pieces_and_rejects_a_third(self):
        import item_sims,trinket_pairs
        db={i:{'id':i,'type':11,'limitCategory':708,'limitQuantity':2} for i in (1,2,3)}
        gear={'items':[{} for _ in range(17)]};gear['items'][0]={'id':1}
        choices=item_sims.choices_for({'id':2},db[2],gear,db)
        self.assertEqual([row[0] for row in choices],[10,11])
        self.assertTrue(trinket_pairs.legal(choices[0][1],db))
        gear['items'][1]={'id':3}
        self.assertEqual(item_sims.choices_for({'id':2},db[2],gear,db),[])
        invalid=choices[0][1];invalid['items'][1]={'id':3}
        self.assertFalse(trinket_pairs.legal(invalid,db))
        db[2]['limitQuantity']=1
        self.assertFalse(trinket_pairs.legal(choices[1][1],db))

    def test_compact_payload_preserves_per_slot_precision_and_deltas(self):
        import os
        if os.environ.get('GUILDSIM_QA_LIBS'):sys.path.insert(0,os.environ['GUILDSIM_QA_LIBS'])
        from lupa.lua51 import LuaRuntime
        import catalog_items
        first={'id':99,'randomSuffix':0,'enchant':0,'name':'Ring','dps':610,'delta':10,'inventorySlot':11,'replacedId':1,'iterations':12500,'comparisonEnchant':7665,'meanError95':1,'provisional':False,'uncertain':False}
        second={**first,'dps':598,'delta':-2,'inventorySlot':12,'replacedId':2,'uncertain':True}
        payload={'items':{'99:0:0':{**first,'alternatives':[first,second]}},'names':{99:'Ring',1:'First',2:'Second'},'errors':{},'baselineDps':600}
        with patch.object(catalog_items,'database',return_value={}),patch('effect_coverage.catalog_metadata',return_value={'missingItemEffects':{}}),patch('browser_data.metadata',return_value={}),patch('browser_data.suffix_names',return_value={}):text=catalog_items.payload_text(payload)
        lua=LuaRuntime(unpack_returned_tuples=True);ns=lua.table();lua.execute(text,'GuildSimBeta',ns)
        row=ns['itemResults']['items']['99:0:0'].alternatives[2]
        self.assertEqual(row.inventorySlot,12);self.assertEqual(row.delta,-2);self.assertEqual(row.iterations,12500);self.assertTrue(row.uncertain);self.assertEqual(row.comparisonEnchant,7665)


class ExhaustiveCatalogTests(unittest.TestCase):
    def test_suffix_combat_stats_survive_the_unit_stats_database_migration(self):
        from gear_policy import viable_ret
        item={'id':101,'scalingOptions':{'0':{'stats':{'2':15},'ilvl':60}}}
        for shape in ({'stats':[12]}, {'unitStats':{'stats':[12],'apiVersion':5}}):
            self.assertTrue(viable_ret(item,7,{7:shape}))
        for shape in ({'stats':[0,0,12]}, {'unitStats':{'stats':[0,0,12],'apiVersion':5}}):
            self.assertFalse(viable_ret(item,7,{7:shape}))

    def test_item_level_floor_keeps_equipped_targets_unknown_levels_and_higher_raid_gear(self):
        from gear_policy import qualified_item_level
        def item(level,ident=1,name='Combat item'):
            return {'id':ident,'name':name,'scalingOptions':{'0':{'ilvl':level}}}
        self.assertFalse(qualified_item_level(item(59)))
        self.assertTrue(qualified_item_level(item(60)))
        self.assertTrue(qualified_item_level(item(90)))
        self.assertTrue(qualified_item_level(item(45),retained_ids={1}))
        self.assertFalse(qualified_item_level(item(80,name='Lucky Fishing Hat'),retained_ids={1}))
        self.assertTrue(qualified_item_level({'id':2,'scalingOptions':{}}))

    def test_catalog_floor_filters_variants_and_reports_why(self):
        import catalog_items
        def item(ident,level):
            return {'id':ident,'name':'Fixture','type':6,'phase':1,'scalingOptions':{'0':{'ilvl':level,'stats':{'0':1}}},'randomSuffixOptions':[7,8]}
        db={1:item(1,59),2:item(2,60),3:item(3,72)}
        with tempfile.TemporaryDirectory() as directory,patch.object(catalog_items,'BASE',Path(directory)):
            specs,excluded=catalog_items.candidates(db,set())
            self.assertEqual({x['id'] for x in specs.values()},{2,3})
            self.assertIn('Below item level 60',excluded['1:7:0'])
            specs,_=catalog_items.candidates(db,set(),60,{1})
            self.assertEqual({x['id'] for x in specs.values()},{1,2,3})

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
        self.assertEqual(bracers['scalingOptions']['0']['stats']['0'],23)
        self.assertEqual(bracers['sources'][0]['drop']['zoneId'],2159)
        self.assertEqual(browser_data.availability(bracers,set())[0],'available')
        shown=browser_data.metadata(db,root)
        self.assertIn('Onyxia',shown[278549][4])

    def test_normal_task_promotes_legacy_quick_config_once_without_optional_second_pass(self):
        import guild_task,tempfile,sys,json
        from unittest.mock import Mock
        modules={n:Mock() for n in ('run','sim_progress','weapon_sims','item_sims','trinket_pairs','target_weights','refresh_scope','addon_maintenance','ultra_bis')}
        import refresh_scope
        modules['refresh_scope'].catalog_config.side_effect=refresh_scope.catalog_config
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'config.json').write_text(json.dumps({'character_race':'Human','refresh_scope':'quick','catalog_reference_trinkets':[{'id':13965},{'id':272437}],'_catalog_reference':True}))
            import os
            with patch.dict(sys.modules,modules),patch.dict(os.environ,{}):
                self.assertEqual(guild_task.execute(root,full=False),0)
            for name in ('weapon_sims','item_sims','trinket_pairs','ultra_bis'):
                modules[name].refresh.assert_called_once()
                self.assertEqual(modules[name].refresh.call_args.args[0]['refresh_scope'],'all')
                self.assertNotIn('catalog_reference_trinkets',modules[name].refresh.call_args.args[0])
                self.assertNotIn('_catalog_reference',modules[name].refresh.call_args.args[0])


class EqualEnchantTests(unittest.TestCase):
    def test_new_item_and_captured_enchant_use_current_slot_enchant(self):
        import item_sims,copy
        gear={'items':[{} for _ in range(17)]};gear['items'][5]={'id':226970,'enchant':7665}
        before=copy.deepcopy(gear);db={226970:{'id':226970,'type':6},278549:{'id':278549,'type':6}}
        for enchant in (0,999):
            spec={'id':278549,'enchant':enchant};choices=item_sims.choices_for(spec,db[278549],gear,db)
            self.assertEqual(choices[0][1]['items'][5],{'id':278549,'randomSuffix':0,'enchant':7665})
            self.assertFalse(choices[0][2]);self.assertEqual(gear,before)

    def test_same_item_with_different_captured_enchant_is_unchanged(self):
        import item_sims
        gear={'items':[{} for _ in range(17)]};gear['items'][5]={'id':226970,'enchant':7665}
        item={'id':226970,'type':6};choices=item_sims.choices_for({'id':226970},item,gear,{226970:item})
        self.assertTrue(choices[0][2]);self.assertEqual(choices[0][1],gear)

    def test_paired_slots_keep_their_own_enchants_in_both_replacement_orders(self):
        import item_sims
        gear={'items':[{} for _ in range(17)]};gear['items'][10]={'id':1,'enchant':100};gear['items'][11]={'id':2,'enchant':200}
        item={'id':3,'type':11};choices=item_sims.choices_for({'id':3,'enchant':999},item,gear,{1:{'id':1},2:{'id':2},3:item})
        self.assertEqual(len(choices),2)
        for slot,equipment,_ in choices:
            self.assertEqual(equipment['items'][slot]['enchant'],gear['items'][slot]['enchant'])
            other=21-slot;self.assertEqual(equipment['items'][other],gear['items'][other])

    def test_unenchanted_baseline_does_not_gain_candidate_enchant(self):
        import item_sims
        gear={'items':[{} for _ in range(17)]};gear['items'][0]={'id':1}
        row=item_sims.choices_for({'id':2,'enchant':999},{'id':2,'type':1},gear,{1:{'id':1},2:{'id':2}})[0]
        self.assertEqual(row[1]['items'][0]['enchant'],0)

    def test_old_enchant_snapshot_is_never_merged_as_current(self):
        import run
        char={'id':'PUBLIC','name':'Public Fixture','class':'paladin','race':'Human','level':60,'gear':{'items':[]},'talents':''}
        old={'combatModel':'same','modelIdentity':run.model_identity(char,'current'),'engineCommit':'same','duration':180,'targetLevel':63}
        fresh=dict(old,enchantPolicy='equipped-slot-v1')
        self.assertFalse(refresh_scope.matching(old,char,fresh))
        self.assertTrue(refresh_scope.matching(dict(old,enchantPolicy='equipped-slot-v1'),char,fresh))


    def test_addon_rejects_old_unequal_results_until_new_policy_is_loaded(self):
        from qa_lua import fixture
        lua,ns=fixture()
        source=(Path(__file__).parent/'bundle/addons/GuildSimBeta/ItemViewer.lua').read_text(encoding='utf-8')
        lua.execute(source,'GuildSimBeta',ns)
        ns.itemResults=lua.table_from({'guid':'Player-TEST','generated':100,'catalogMode':True,'sourceExport':'export'},recursive=True)
        self.assertFalse(ns.ItemComparisonsFresh()[0])
        ns.itemResults.enchantPolicy='equipped-slot-v1'
        ns.LiveSimExport=lua.eval('function()return "export"end')
        ns.SameCombatExport=lua.eval('function()return true end')
        self.assertTrue(ns.ItemComparisonsFresh())


    def test_enchanted_hover_uses_equal_enchant_catalog_entry(self):
        from qa_lua import fixture
        lua,ns=fixture()
        lua.execute((Path(__file__).parent/'bundle/addons/GuildSimBeta/ItemViewer.lua').read_text(encoding='utf-8'),'GuildSimBeta',ns)
        ns.ItemEligibility=lua.eval('function()return true end')
        ns.IsItemSimSupported=lua.eval('function()return true end')
        ns.LiveSimExport=lua.eval('function()return "export"end')
        ns.itemResults=lua.table_from({'guid':'Player-TEST','generated':100,'sourceExport':'export','catalogMode':True,'enchantPolicy':'equipped-slot-v1','baselineDps':600,'items':{'278549:0:0':{'id':278549,'name':'Bracers','delta':1,'percent':.1,'dps':601,'comparisonEnchant':7665,'replacedId':226970,'replacedName':'Soulforge','iterations':25000}}},recursive=True)
        row=ns.ItemComparison('item:278549:7665:0:0:0:0:0:0')
        self.assertEqual(row.delta,1);self.assertEqual(row.comparisonEnchant,7665)

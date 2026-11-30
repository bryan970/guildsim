import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
import helper as h
import ret_runtime
from pipeline.gear_policy import is_fishing_gear,FISHING_IDS
sys.path.insert(0,str(Path(__file__).parent/'pipeline'))
import weapon_sims,item_sims,browser_data,build_prebis

class FishingGearTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw={r['id']:r for r in json.loads(Path('engine/upstream/assets/database/db.json').read_text(encoding='utf-8'))['items']}
    def test_forever_fishing_gear_blocked_even_when_database_calls_rod_a_polearm(self):
        for ident in (19022,19969,19970,19972,19979,259846,276203,276272,276273):
            item=self.raw[ident]
            with self.subTest(item=ident):
                self.assertTrue(is_fishing_gear(item));self.assertFalse(h.eligible(item,{'class':'paladin','race':'Undead'},'ret'))
                if item.get('type')in item_sims.SLOTS:self.assertIn('Fishing',item_sims.validate({'id':ident},self.raw,set())[1])
        self.assertEqual(self.raw[276203]['weaponType'],6)
    def test_rods_excluded_from_catalog_and_explicit_queue(self):
        db={276203:self.raw[276203]};gear={'items':[{} for _ in range(17)]}
        self.assertFalse(weapon_sims.catalog_specs(db))
        choices,_=weapon_sims.candidates(db,gear,[{'id':276203}]);self.assertFalse(choices)
    def test_supported_database_and_browser_have_no_fishing_gear(self):
        with patch.object(build_prebis,'BASE',h.BASE/'ret-engine'):db=build_prebis.database()
        self.assertFalse(set(db)&FISHING_IDS)
        rows=browser_data.metadata(self.raw,h.BASE/'ret-engine')
        self.assertFalse(set(rows)&FISHING_IDS)
        self.assertIn(281891,rows) # Fishscale Hauberk is normal combat armor.
    def test_detection_keeps_combat_items_with_fish_in_name(self):
        for name in ('Fishscale Hauberk','Spearfisher\'s Waders','Rockhide Strongfish'):
            self.assertFalse(is_fishing_gear({'id':123,'name':name}))
        self.assertTrue(is_fishing_gear({'id':999999,'name':'New Fishing Boots'}))
        self.assertTrue(is_fishing_gear({'id':999998,'itemClass':2,'itemSubclass':20}))
    def lua_fixture(self):
        from test_ret_browser import GearBrowserTests
        lua,ns=GearBrowserTests().fixture()
        lua.execute((h.BASE/'addons/GuildSimBeta/Engine.lua').read_text(encoding='utf-8'),'GuildSimBeta',ns)
        ns.engineCommit=None
        return lua,ns
    def test_live_capture_manual_and_inspection_queues_ignore_fishing(self):
        lua,ns=self.lua_fixture()
        for ident in (19969,19972,19979,276203,259846):
            with self.subTest(item=ident):
                self.assertFalse(ns.ItemEligibility(ident)[0]);self.assertFalse(ns.QueueItem(ident));self.assertEqual(ns.QueueItems(ident),0)
                self.assertFalse(ns.QueueWeaponLink(ident));self.assertFalse(ns.QueueInspectedItem(ident))
        lua.execute('C_Container={GetContainerNumSlots=function()return 1 end,GetContainerItemLink=function()return "item:19972" end};NUM_BAG_SLOTS=0')
        ns.QueueItems()
        owned=lua.globals().GuildSimBetaDB.quickItems['TEST'];self.assertEqual(len(list(owned.keys())),0)
    def test_old_cached_fishing_results_hidden_from_browser(self):
        lua,ns=self.lua_fixture()
        ns.itemResults=lua.table_from({'names':{19972:'Lucky Fishing Hat',1:'Combat helm'},'items':{'19972:0:0':{'id':19972,'name':'Lucky Fishing Hat','dps':9999},'1:0:0':{'id':1,'name':'Combat helm','dps':600}},'browserItems':{19972:[1,2,'','Quest','Fishing'],1:[1,3,'','Drop','Boss']}},recursive=True)
        rows,_=ns.GearBrowserRows(1,False);self.assertEqual([r.id for r in rows.values()],[1])
    def test_fishing_equipped_baseline_is_rejected_before_runtime_writes(self):
        from test_ret_runtime import RuntimeTests
        fixture=RuntimeTests();fixture.setUp()
        try:
            entry=copy.deepcopy(fixture.entry);entry['character']['gear']['items'][14]={'id':276203}
            with self.assertRaisesRegex(ValueError,'Equip your combat gear'):ret_runtime.bootstrap(entry,fixture.settings,h.BASE,fixture.state)
            self.assertFalse(ret_runtime.workspace_for(entry,fixture.state).exists())
        finally:fixture.tearDown()

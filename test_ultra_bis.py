import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'pipeline'))
import ultra_bis
from build_prebis import database
import test_ret_browser as browser_tests


class UltraBisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.presets=json.loads((ROOT/'bundle/ret-engine/ultra-bis-presets.json').read_text())
        root=ROOT/'bundle/ret-engine/vendor/forever-master/assets/database'
        cls.db={r['id']:r for name in ('db.json','leftover_db.json') for r in json.loads((root/name).read_text())['items']}

    def character(self):
        gear=copy.deepcopy(self.presets['sets'][0]['equipment'])
        for i,spec in enumerate(gear['items']):
            if spec.get('id'):spec['enchant']=7000+i
        return dict(gear=gear,professions=[{'name':'Mining'},{'name':'Enchanting'}])

    def test_complete_sets_are_legal_zero_tier_and_equal_slot_enchanted(self):
        char=self.character();before=copy.deepcopy(char)
        sets=ultra_bis.build_sets(self.presets,char,self.db)
        self.assertEqual(sets['ultra']['tierPieces'],0)
        self.assertEqual(sets['tier']['tierPieces'],5)
        for value in sets.values():
            self.assertEqual(len([s for s in value['equipment']['items'] if s.get('id')]),16)
            for slot,spec in enumerate(value['equipment']['items']):
                if spec.get('id'):self.assertEqual(spec['enchant'],char['gear']['items'][slot]['enchant'])
        self.assertEqual(char,before)

    def test_rejects_fishing_wrong_slot_and_tier_piece_in_no_tier_target(self):
        for ident in (6256,self.presets['sets'][0]['equipment']['items'][2]['id']):
            presets=copy.deepcopy(self.presets);presets['sets'][1]['equipment']['items'][0]={'id':ident}
            with self.assertRaises(ValueError):ultra_bis.build_sets(presets,self.character(),self.db)
        presets=copy.deepcopy(self.presets);presets['sets'][1]['equipment']['items'][2]=copy.deepcopy(presets['sets'][0]['equipment']['items'][2])
        with self.assertRaisesRegex(ValueError,'set piece'):ultra_bis.build_sets(presets,self.character(),self.db)

    def test_rejects_unique_pair_and_unmet_profession(self):
        presets=copy.deepcopy(self.presets);gear=presets['sets'][1]['equipment']['items'];gear[11]=copy.deepcopy(gear[10])
        db=copy.deepcopy(self.db);db[gear[10]['id']]['unique']=True
        with self.assertRaisesRegex(ValueError,'unique'):ultra_bis.build_sets(presets,self.character(),db)
        db=copy.deepcopy(self.db);db[self.presets['sets'][1]['equipment']['items'][0]['id']]['requiredProfession']=4
        with self.assertRaisesRegex(ValueError,'profession'):ultra_bis.build_sets(self.presets,self.character(),db)

    def test_verdict_requires_paired_separation_and_complete_models(self):
        self.assertEqual(ultra_bis.verdict(13.6,1.2),'higher')
        self.assertEqual(ultra_bis.verdict(-13.6,1.2),'lower')
        self.assertEqual(ultra_bis.verdict(.4,1.2),'tie')
        self.assertEqual(ultra_bis.verdict(13.6,1.2,True),'partial')

    def screen(self):
        lua,ns=browser_tests.GearBrowserTests().fixture()
        ns.engineCommit='current';ns.LiveSimExport=lua.eval('function()return "capture"end')
        ns.SameCombatExport=lua.eval('function(a,b)return a==b end')
        row=dict(slot='Head',id=278488,name='No-tier helm',enchant=2543,quality=4,source='Raid boss',availability='available')
        ns.ultraBis=lua.table_from(dict(guid='TEST',sourceExport='capture',generated=90,engineCommit='current',complete=True,
            policy=ultra_bis.POLICY,iterations=12500,currentDps=774.2,deltaVsTier=13.6,pairedError95=1.2,verdict='higher',
            sets={'tier':{'dps':898.8,'rows':[row]},'ultra':{'dps':912.5,'rows':[copy.deepcopy(row)]}}),recursive=True)
        return lua,ns

    def test_screen_renders_complete_set_totals_and_separate_gear_targets(self):
        lua,ns=self.screen();ns.ShowGearBrowser('gear');browser=lua.globals().GuildSimBetaGearBrowser
        browser.ultraTab.scripts.OnClick();f=lua.globals().GuildSimBetaUltraBis
        self.assertTrue(f.shown);self.assertFalse(browser.shown)
        self.assertIn('912.5',f.ultra.value);self.assertIn('898.8',f.tier.value)
        self.assertIn('+13.6',f.verdict.value);self.assertIn('No tier leads',f.verdict.value)
        self.assertIn('0 set pieces',f.target.value)
        self.assertEqual(f.rows[1].item.value,'No-tier helm')
        self.assertTrue(f.rows[1].shown);self.assertFalse(f.rows[2].shown)
        f.tierButton.scripts.OnClick();self.assertIn('five-piece Justice',f.target.value)
        self.assertLessEqual(-f.rows[16].anchor[3]+f.rows[16].height,647)

    def test_screen_hides_dps_for_old_engine_changed_capture_or_low_precision(self):
        for field,value in [('engineCommit','old'),('sourceExport','old'),('iterations',500)]:
            lua,ns=self.screen();ns.ultraBis[field]=value;ns.ShowUltraBis();f=lua.globals().GuildSimBetaUltraBis
            self.assertIn('Pending',f.ultra.value);self.assertNotIn('912.5',f.ultra.value)
            self.assertNotIn('No tier leads',f.verdict.value)
            self.assertTrue(f.rows[1].shown)

    def test_profile_transport_loads_only_matching_character_and_skips_empty_data(self):
        import ret_runtime
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);work=root/'work';addon=root/'game';(work/'addon').mkdir(parents=True);addon.mkdir()
            file=work/'addon/UltraBisResults.lua';file.write_text('local _,ns=...\nns.ultraBis={guid="TEST",currentDps=123}\n')
            ret_runtime.publish_profiles(work,{'character':{'id':'TEST'}},ROOT/'bundle',root/'state',addon)
            text=(addon/'Profiles.lua').read_text()
            lua,ns=browser_tests.GearBrowserTests().fixture();lua.execute(text,'GuildSimBeta',ns)
            self.assertEqual(ns.ultraBis.currentDps,123)
            other_lua,other_ns=browser_tests.GearBrowserTests().fixture();other_lua.execute('function UnitGUID()return "OTHER"end')
            other_lua.execute(text,'GuildSimBeta',other_ns);self.assertIsNone(other_ns.ultraBis)
            file.write_text('local _,ns=...\nns.ultraBis=nil\n');(work/'addon/Weights.lua').write_text('local _,ns=...\nns.payload={guid="TEST"}\n')
            ret_runtime.publish_profiles(work,{'character':{'id':'TEST'}},ROOT/'bundle',root/'state',addon)
            self.assertNotIn('ns.ultraBis=nil',(addon/'Profiles.lua').read_text())


if __name__=='__main__':unittest.main()

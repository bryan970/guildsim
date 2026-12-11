import unittest
from pathlib import Path
from qa_lua import fixture


class StandaloneTests(unittest.TestCase):
    def test_encounter_conditions_preserve_explicit_values_and_reject_invalid_types(self):
        import sys,copy
        sys.path.insert(0,str(Path(__file__).parent/'pipeline'))
        import fight_profiles
        root=Path(__file__).parent/'bundle/ret-engine'
        conditions={'zoneId':17185,'timeOfDay':12,'season':16,'inWater':False,'areaTypes':[8]}
        profile={'key':'hyjal-night','target':{},'encounter':conditions}
        request={'encounter':{'targets':[{'level':63}],'duration':180,'inWater':True}}
        fight_profiles.apply(request,profile,root)
        self.assertEqual(request['encounter'],dict(conditions,targets=[{'level':63}],duration=180))
        for field,value in [('zoneId',True),('zoneId',-1),('timeOfDay',14),('season',11),('inWater',1),('areaTypes',[True]),('duration',300)]:
            bad=copy.deepcopy(profile);bad['encounter']={field:value}
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):fight_profiles.validate(bad,root)

    def setUp(self):
        self.lua, self.ns = fixture()
        self.root = Path(__file__).parent / 'bundle/addons/GuildSimBeta'
        self.lua.execute('''
            C_Timer={After=function()end}
            function UnitLevel()return 60 end
            local addon={BuildExport=function()return "export"end}
            function LibStub()return {GetAddon=function()return addon end}end
        ''')
        self.ns.ReadExport = self.lua.eval('function()return true,"export"end')
        self.load('GearMaticPolicy.lua')
        self.load('Bridge.lua')
        self.ns.payload = self.lua.table_from(dict(guid='Player-TEST', generated=100,
            sourceExport='export', mode='current', runId='current-run', scenario='fixture'))
        self.ns.WeaponData = self.lua.eval('function()return {weapons={}} end')
        self.ns.ItemsCovered = self.lua.eval('function()return true end')
        self.load('Progress.lua')

    def load(self, name):
        self.lua.execute('return function(...)\n' + (self.root / name).read_text(encoding='utf8') + '\nend')('GuildSimBeta', self.ns)

    def test_current_results_ready_without_gearmatic(self):
        self.assertFalse(self.ns.gearMaticIntegration)
        self.assertEqual(self.ns.ProgressState()[0:2], (3, 'Up to date'))
        self.ns.ShowProgress()
        texts = [n.value for _, n in self.lua.globals().nodes.items()]
        self.assertNotIn('Use equipped weights', texts)
        self.assertNotIn('Use farming weights', texts)
        self.assertNotIn('Apply loaded weights', texts)

    def test_standalone_still_rejects_stale_or_foreign_results(self):
        self.ns.payload.sourceExport = 'different gear'
        self.assertNotEqual(self.ns.ProgressState()[0], 3)
        self.assertFalse(self.ns.VerifyWeights()[0])
        self.lua.globals().SlashCmdList.GUILDSIMRETBRIDGE('equipped')
        self.assertIsNone(self.lua.globals().GuildSimBetaDB)
        self.ns.payload.sourceExport = 'export'
        self.ns.payload.guid = 'someone else'
        self.assertFalse(self.ns.VerifyWeights()[0])

    def test_current_and_target_views_work_without_import_api(self):
        self.lua.globals().SlashCmdList.GUILDSIMRETBRIDGE('equipped')
        self.assertEqual(self.lua.globals().GuildSimBetaDB.weightView, 'equipped')
        self.ns.targetWeights = self.lua.table_from(dict(guid='Player-TEST', generated=100,
            mode='planning', context='target', runId='target-run', scenario='target fixture'))
        self.lua.globals().SlashCmdList.GUILDSIMRETBRIDGE('targetweights')
        self.assertEqual(self.lua.globals().GuildSimBetaDB.weightView, 'target')
        self.assertEqual(self.ns.SelectedWeightPayload().runId, 'target-run')

    def test_enabled_optional_integration_still_reports_import_failure(self):
        self.ns.gearMaticIntegration = True
        self.ns.VerifyWeights = self.lua.eval('function()return false,"Actual scale mismatch"end')
        state = self.ns.ProgressState()
        self.assertEqual(state[3], 'apply')
        self.assertEqual(state[2], 'Actual scale mismatch')

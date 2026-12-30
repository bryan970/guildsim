import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import helper as h
import updates as u
from prepare_bundle import manifest

class ReloadUpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.game=self.root/'game';(self.game/'Interface/AddOns').mkdir(parents=True);(self.game/'WTF').mkdir()
        self.base=self.root/'release';self.addon=self.base/'addons/GuildSimBeta';self.addon.mkdir(parents=True)
        (self.base/'addons/WowSimsExporter').mkdir();(self.base/'addons/WowSimsExporter/WowSimsExporter.toc').write_text('exporter')
        self.toc='## Interface: 16001\n## Version: old\n## Dependencies: WowSimsExporter\n## SavedVariables: GuildSimBetaDB\nBridge.lua\nResults.lua\n'
        (self.addon/'GuildSimBeta.toc').write_text(self.toc);(self.addon/'.guildsim-owned').write_text('owned')
        (self.addon/'Bridge.lua').write_text('old code');(self.addon/'Results.lua').write_text('template')
        manifest(self.base);h.install(self.game,self.base,False)
        self.live=self.game/'Interface/AddOns/GuildSimBeta'
        self.saved=self.game/'WTF/Account/test/SavedVariables/GuildSimBeta.lua';self.saved.parent.mkdir(parents=True);self.saved.write_text('private live settings')
    def tearDown(self):self.tmp.cleanup()
    def test_live_update_changes_code_preserves_results_and_saved_variables(self):
        (self.live/'Results.lua').write_text('personal results');(self.addon/'Bridge.lua').write_text('new code')
        (self.addon/'GuildSimBeta.toc').write_text(self.toc.replace('Version: old','Version: new'));manifest(self.base)
        with patch('helper.game_running',return_value=True):result=h.install(self.game,self.base,details=True)
        self.assertTrue(result['reloadRequired']);self.assertIn('/reload',result['message'])
        self.assertEqual((self.live/'Bridge.lua').read_text(),'new code');self.assertEqual((self.live/'Results.lua').read_text(),'personal results')
        self.assertEqual(self.saved.read_text(),'private live settings');self.assertEqual((Path(result['backup'])/'Bridge.lua').read_text(),'old code')
    def test_changed_load_contract_is_deferred_without_any_write(self):
        for contract in (self.toc+'Extra.lua\n',self.toc.replace('SavedVariables: GuildSimBetaDB','SavedVariables: NewDB'),self.toc.replace('Interface: 16001','Interface: 16002'),self.toc.replace('Bridge.lua\nResults.lua','Results.lua\nBridge.lua')):
            with self.subTest(contract=contract):
                (self.addon/'GuildSimBeta.toc').write_text(contract);manifest(self.base)
                with patch('helper.game_running',return_value=True),self.assertRaisesRegex(ValueError,'Close WoW'):h.install(self.game,self.base)
                self.assertEqual((self.live/'GuildSimBeta.toc').read_text(),self.toc);self.assertEqual(self.saved.read_text(),'private live settings')
    def test_new_lua_or_xml_includes_are_deferred(self):
        for name in ('Extra.lua','Include.xml'):
            with self.subTest(name=name):
                extra=self.addon/name;extra.write_text('new file')
                self.assertTrue(h.reload_blocker(self.game,self.base));extra.unlink()
    def test_live_activation_uses_reload_and_keeps_rollback(self):
        state=self.root/'state';target=state/('releases/'+h.VERSION)
        import shutil
        shutil.copytree(self.base,target);h.save(state/'active.json',{'version':'old'});h.save(state/'pending-update.json',{'version':h.VERSION,'sequence':42})
        h.save(state/'update-request.json',{'version':h.VERSION})
        (target/'GuildSim Launcher.exe').write_bytes(b'fixture launcher')
        pending=h.read_json(state/'pending-update.json')
        with patch('updates.verify_directory'),patch('updates.activation_target',return_value=(target,{'sequence':42},pending)),patch('updates.process_alive',return_value=False),patch('helper.game_running',return_value=True),patch('updates.subprocess.Popen')as launch:
            u.activate(target,123,self.game,state)
        self.assertEqual(h.read_json(state/'active.json')['version'],h.VERSION);self.assertEqual(h.read_json(state/'active.json')['previous'],'old')
        self.assertTrue(h.read_json(state/'last-update.json')['reloadRequired']);self.assertTrue(Path(h.read_json(state/'update-rollback.json')['addonBackup']).is_dir())
        self.assertFalse((state/'pending-update.json').exists());self.assertFalse((state/'update-request.json').exists());launch.assert_called_once()
    def test_first_install_and_missing_exporter_still_need_client_restart(self):
        import shutil
        shutil.rmtree(self.game/'Interface/AddOns/WowSimsExporter')
        self.assertIn('dependency',h.reload_blocker(self.game,self.base))
        shutil.rmtree(self.live)
        self.assertIn('first',h.reload_blocker(self.game,self.base))
    def test_failed_directory_swap_restores_live_addon(self):
        real=Path.rename
        def fail(path,target):
            if path.name.startswith('.GuildSimBeta-stage-'):raise OSError('fixture swap failure')
            return real(path,target)
        with patch('helper.game_running',return_value=True),patch.object(Path,'rename',fail),self.assertRaisesRegex(OSError,'swap failure'):h.install(self.game,self.base)
        self.assertEqual((self.live/'Bridge.lua').read_text(),'old code');self.assertEqual(self.saved.read_text(),'private live settings')

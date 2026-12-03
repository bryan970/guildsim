import json,queue,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import helper as h
import updates as u

class ManualUpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.state=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_cached_engine_status_uses_installed_release_after_upgrade(self):
        base=self.state/'release';base.mkdir();h.save(base/'manifest.json',{'engineVersion':'v1.0.19'})
        h.save(self.state/'engine-release-check.json',{'checkedAt':1000,'installed':'v1.0.14','latest':'v1.0.19','newer':True,'status':'ok'})
        result=u.upstream_release(base,self.state,now=1001,fetcher=Mock(side_effect=AssertionError('Cache should avoid a fetch')))
        self.assertEqual(result['installed'],'v1.0.19');self.assertFalse(result['newer'])
    def test_automatic_check_never_downloads_stages_or_approves(self):
        app=SimpleNamespace(checking_update=False,downloading_update=False,events=queue.Queue(),refresh_update_ui=Mock())
        offer={'metadata':{'version':'0.2.1-beta.1'},'raw':b'metadata','signature':b'signature'}
        with patch('helper.STATE',self.state),patch('updates.upstream_release',return_value={'installed':h.ENGINE_VERSION}),patch('updates.release_offer',return_value=offer),patch('updates.stage')as stage,patch('updates.approve_update')as approve,patch('helper.threading.Thread',side_effect=lambda target,daemon:SimpleNamespace(start=target)):
            h.App.check_updates(app,False)
        self.assertEqual([app.events.get()[0]for _ in range(3)],['engine','offer','check_done']);stage.assert_not_called();approve.assert_not_called();self.assertFalse((self.state/'pending-update.json').exists())
    def test_release_offer_fetches_signed_metadata_only(self):
        import test_updates
        fixture=test_updates.UpdateTests();fixture.setUp()
        try:
            _,data,raw,sig=fixture.package();calls=[]
            def fetch(url,limit):calls.append(url);return sig if url.endswith('.sig')else raw
            with patch('updates.stage',side_effect=AssertionError('Offer lookup cannot stage a build')):
                offer=u.release_offer(h.BASE,self.state,fetch)
            self.assertEqual(offer['metadata']['version'],data['version']);self.assertEqual(len(calls),2);self.assertNotIn(data['url'],calls);self.assertFalse((self.state/'pending-update.json').exists())
        finally:fixture.tearDown()
    def app_for_poll(self):
        return SimpleNamespace(pending_update=self.state/'releases/0.2.1-beta.1',events=queue.Queue(),install_requested=False,busy=False,downloading_update=False,rollback_required=False,pending_install=False,job_ok=False,settings={'root':'game'},watch=SimpleNamespace(get=lambda:False),auto_updates=SimpleNamespace(get=lambda:False),catalog_due=None,last_update_check=time.time(),window=Mock(),poll=Mock())
    def test_staged_update_waits_for_user_idle_and_compatible_addon(self):
        app=self.app_for_poll()
        with patch('helper.STATE',self.state),patch('updates.finish_launcher_update'),patch('updates.launch_activation')as launch,patch('updates.activation_blocker',return_value=None)as blocker:
            h.App.poll(app);launch.assert_not_called()
            app.install_requested=True;app.busy=True;h.App.poll(app);launch.assert_not_called()
            app.busy=False;blocker.return_value='Close WoW for changed addon files.';app.update_note=Mock();h.App.poll(app);launch.assert_not_called()
            blocker.return_value=None;h.App.poll(app);launch.assert_called_once();app.window.destroy.assert_called_once()
    def test_auto_install_opt_in_requests_update_while_waiting_for_idle(self):
        app=self.app_for_poll();app.settings['auto_install_updates']=True;app.update_error=None;app.app_offer=None;app.busy=True;app.trigger_update=Mock()
        with patch('helper.STATE',self.state),patch('updates.finish_launcher_update'),patch('updates.launch_activation')as launch:
            h.App.poll(app)
        app.trigger_update.assert_called_once();launch.assert_not_called()
    def test_auto_install_error_does_not_retry_each_poll(self):
        app=self.app_for_poll();app.settings['auto_install_updates']=True;app.update_error='Download failed';app.app_offer=None;app.trigger_update=Mock()
        with patch('helper.STATE',self.state),patch('updates.finish_launcher_update'):h.App.poll(app)
        app.trigger_update.assert_not_called()
    def test_install_button_approves_only_the_requested_release(self):
        app=SimpleNamespace(pending_update=self.state/'releases/0.2.1-beta.1',downloading_update=False,install_requested=False,refresh_update_ui=Mock())
        with patch('helper.STATE',self.state),patch('updates.h.STATE',self.state):h.App.trigger_update(app)
        self.assertTrue(app.install_requested);self.assertTrue(u.update_approved('0.2.1-beta.1',self.state));self.assertFalse(u.update_approved('0.2.1-beta.2',self.state))
    def test_notifications_are_deduplicated_across_restarts(self):
        self.assertTrue(u.notification_needed('engine','v1.0.20',self.state));self.assertFalse(u.notification_needed('engine','v1.0.20',self.state));self.assertTrue(u.notification_needed('engine','v1.0.21',self.state))
    def test_display_repair_preserves_valid_character_names(self):
        self.assertEqual(h.display_text('Browse\u00e2\u20ac\u00a6'),'Browse...')
        self.assertEqual(h.display_text('GuildSim \u00c2\u00b7 Ret'),'GuildSim  |  Ret')
        self.assertEqual(h.display_text('Andr\u00e9'),'Andr\u00e9')
    def test_numeric_beta_versions_and_final_release_order(self):
        self.assertGreater(u.version_key('0.2.0-beta.10'),u.version_key('0.2.0-beta.9'))
        self.assertGreater(u.version_key('0.2.0'),u.version_key('0.2.0-beta.10'))
        self.assertGreater(u.version_key('v1.0.19'),u.version_key('v1.0.14'))

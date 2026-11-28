import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import helper as h
import guild_review as review
import test_addon as addon_fixture

ADDON=Path(__file__).parent/'bundle/addons/GuildSimBeta'

class GuildLinkTests(unittest.TestCase):
    def client(self,warrior=False):
        lua,ns=addon_fixture.AddonTests().fixture(warrior=warrior)
        lua.execute('''
          clock=100; sent={};captures=0
          function time()return clock end
          function IsInGuild()return true end
          function GetNormalizedRealmName()return "Realm" end
          function GetNumGuildMembers()return 2 end
          function GetGuildRosterInfo(i)return i==1 and "Alice-Realm" or "Bob-Realm" end
          C_ChatInfo={RegisterAddonMessagePrefix=function()end,SendAddonMessage=function(prefix,text,channel,target)table.insert(sent,{prefix,text,channel,target})end}
          local oldCreate=CreateFrame
          function CreateFrame(...)local f=oldCreate(...);f.TitleText=node();return f end
        ''')
        ns.GuildCapture=lua.eval('function()captures=captures+1 end')
        ns.engineCommit='d'*40
        lua.execute((ADDON/'GuildLink.lua').read_text(encoding='utf-8'),'GuildSimBeta',ns)
        return lua,ns

    def enabled(self,lua):lua.execute('GuildSimBetaDB={guildReview={enabled={["Player-TEST"]=true}}}')

    def deliver(self,ns,data,kind='R',sender='Alice-Realm',channel='GUILD',ident='100.1',reverse=False):
        body=ns.GuildLink.Pack(data)
        parts=[body[i:i+180] for i in range(0,len(body),180)]or['']
        order=list(range(len(parts)))
        if reverse:order.reverse()
        for i in order:ns.GuildLink.Receive('GSimReview1',f'{kind}|{ident}|{i+1}|{len(parts)}|{parts[i]}',channel,sender)

    def record(self,lua,**extra):
        return lua.table_from({'profile':'disc-raid','engine':'d'*40,'generated':100,'metric':'HPS','score':500,'duration':180,'targetLevel':63,'complete':'1',**extra})

    def test_disabled_client_neither_sends_nor_stores(self):
        lua,ns=self.client();self.deliver(ns,self.record(lua));self.assertIsNone(lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'])
        self.assertFalse(ns.GuildLink.Send('Q',lua.table_from({'profile':'all'}),'GUILD'));ns.GuildLink.Tick();self.assertEqual(len(lua.globals().sent),0)

    def test_chunks_reassemble_out_of_order_and_replays_do_not_replace(self):
        lua,ns=self.client();self.enabled(lua);r=self.record(lua,assumptions='x'*1800)
        self.deliver(ns,r,reverse=True);stored=lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'];self.assertEqual(stored.assumptions,'x'*1800)
        r.score=999;self.deliver(ns,r);self.assertEqual(stored.score,'500')

    def test_delayed_report_cannot_replace_newer_or_complete_result(self):
        lua,ns=self.client();self.enabled(lua);self.deliver(ns,self.record(lua))
        lua.globals().clock=120
        self.deliver(ns,self.record(lua,generated=90,score=999),ident='120.1')
        self.assertEqual(lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'].score,'500')
        lua.globals().clock=140
        self.deliver(ns,self.record(lua,complete='0',score=999),ident='140.1')
        self.assertEqual(lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'].complete,'1')

    def test_non_guild_sender_and_wrong_channel_rejected(self):
        lua,ns=self.client();self.enabled(lua)
        self.deliver(ns,self.record(lua),sender='Intruder-Realm');self.deliver(ns,self.record(lua),channel='PARTY',ident='100.2')
        self.assertIsNone(lua.globals().GuildSimBetaDB.guildReview.reports['Intruder-Realm']);self.assertIsNone(lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'])

    def test_receive_proposal_does_not_apply_until_owner_accepts(self):
        lua,ns=self.client();self.enabled(lua)
        data=lua.table_from({'profile':'disc-raid','duration':300,'assignment':'tank','note':'Try tank assignment'})
        self.deliver(ns,data,'P',channel='WHISPER');self.assertEqual(lua.globals().captures,0);self.assertIsNone(lua.globals().GuildSimBetaDB.characters)
        self.assertTrue(ns.GuildLink.Accept());state=lua.globals().GuildSimBetaDB.characters['Player-TEST'];self.assertEqual(state.reviewScenario.duration,300);self.assertEqual(state.healingAssignment,'tank');self.assertEqual(lua.globals().captures,1)
        self.assertFalse(ns.GuildLink.Accept())

    def test_invalid_wrong_profile_or_expired_proposals_cannot_apply(self):
        lua,ns=self.client();self.enabled(lua)
        self.deliver(ns,lua.table_from({'profile':'ret','duration':180,'targetLevel':63}),'P',channel='WHISPER');self.assertFalse(ns.GuildLink.Accept())
        self.deliver(ns,lua.table_from({'profile':'disc-raid','duration':-1,'assignment':'group'}),'P',channel='WHISPER',ident='100.2');self.assertFalse(ns.GuildLink.Accept())
        lua.globals().clock=130
        self.deliver(ns,lua.table_from({'profile':'disc-raid','duration':180,'assignment':'group'}),'P',channel='WHISPER',ident='130.1');lua.globals().clock=731;self.assertFalse(ns.GuildLink.Accept());self.assertEqual(lua.globals().captures,0)

    def test_bounded_queue_and_malformed_wire(self):
        lua,ns=self.client();self.enabled(lua)
        self.assertIsNone(ns.GuildLink.Unpack('profile=ret&profile=ret'));self.assertIsNone(ns.GuildLink.Unpack('profile=ret%QZ'))
        self.assertIsNone(ns.GuildLink.Unpack('code=print%28%29'));self.assertIsNone(ns.GuildLink.Unpack('note=%00'))
        self.assertTrue(ns.GuildLink.Send('R',self.record(lua,assumptions='a'*5000),'GUILD'))
        self.assertTrue(ns.GuildLink.Send('R',self.record(lua,assumptions='b'*5000),'GUILD'))
        self.assertTrue(ns.GuildLink.Send('R',self.record(lua,assumptions='c'*5000),'GUILD'))
        self.assertFalse(ns.GuildLink.Send('R',self.record(lua,assumptions='d'*5000),'GUILD'))
        lua.globals().GuildSimBetaDB.guildReview.enabled['Player-TEST']=False;ns.GuildLink.Tick();self.assertEqual(len(lua.globals().sent),0)

    def test_guild_review_screen_builds_and_lists_report(self):
        lua,ns=self.client();self.enabled(lua);self.deliver(ns,self.record(lua));ns.ShowGuildReview()
        window=lua.globals().GuildSimGuildReview;self.assertTrue(window.shown);self.assertIn('Alice-Realm',window.rows[1].value)
        window.rows[1].scripts.OnClick();self.assertIn('Alice-Realm',window.details.value)

    def test_two_clients_send_and_receive_real_summary_without_private_fields(self):
        alice,an=self.client(True);bob,bn=self.client(True);self.enabled(alice);self.enabled(bob)
        an.results=alice.table_from({'Player-TEST':{'guid':'Player-TEST','version':h.VERSION,'engine':'d'*40,'generated':100,'profile':'prot-warrior','duration':180,'equipped':[],'baseline':{'tankModel':'native-prot-warrior-1','capEligible':False,'defense':430,'requiredDefense':440,'critChance':.4},'tankScenario':{'targetLevel':63,'incomingHps':760,'bossDamage':2601,'swingSpeed':2},'rows':[],'talents':'05-05050005-150531120300001351','privateExport':'SECRET'}},recursive=True)
        record=an.GuildLink.Report();self.assertIsNotNone(record);self.assertEqual(record.metric,'BELOW CAP')
        self.assertTrue(an.GuildLink.Send('R',record,'GUILD'))
        for _ in range(30):an.GuildLink.Tick()
        for packet in alice.globals().sent.values():
            self.assertLessEqual(len(packet[2].encode()),255);self.assertNotIn('SECRET',packet[2]);bn.GuildLink.Receive(packet[1],packet[2],packet[3],'Alice-Realm')
        received=bob.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'];self.assertEqual(received.metric,'BELOW CAP');self.assertEqual(received.score,'0');self.assertEqual(received.defense,'430')

    def test_tank_report_and_accept_preserve_hard_gate(self):
        lua,ns=self.client(True);self.enabled(lua)
        self.deliver(ns,lua.table_from({'profile':'prot-warrior','duration':180,'targetLevel':63,'incomingHps':0,'bossDamage':4000,'swingSpeed':2,'defense':0}),'P',channel='WHISPER')
        self.assertTrue(ns.GuildLink.Accept());s=lua.globals().GuildSimBetaDB.characters['Player-TEST'];self.assertEqual(s.tankIncomingHps,0);self.assertIsNone(s.reviewScenario.defense)

class ReviewSettingsTests(unittest.TestCase):
    def test_settings_are_profile_specific_finite_and_allowlisted(self):
        self.assertEqual(review.accepted_settings({'profile':'prot-warrior','duration':180,'incomingHps':0},'prot-warrior'),{'duration':180,'incomingHps':0})
        for value in ({'profile':'ret','duration':180,'script':'run'},{'profile':'ret','duration':float('nan')},{'profile':'ret','duration':True},{'profile':'disc-raid','duration':240},{'profile':'prot-warrior','defenseCap':0}):
            with self.subTest(value=value),self.assertRaises(ValueError):review.accepted_settings(value,value['profile'])
        with self.assertRaises(ValueError):review.accepted_settings({'profile':'ret','duration':180},'disc-raid')

    def test_ret_proposal_only_updates_selected_assumptions_once(self):
        with tempfile.TemporaryDirectory()as tmp:
            w=Path(tmp);h.save(w/'scenario.json',{'duration':180,'target_level':63,'raid_buffs':{'windfuryTotem':True},'target_gear':{'items':[{'id':1}]}})
            request={'reviewScenario':{'profile':'ret','duration':300,'targetLevel':62}}
            review.apply_ret_settings(w,request);s=h.read_json(w/'scenario.json');self.assertEqual(s['duration'],300);self.assertTrue(s['raid_buffs']['windfuryTotem']);self.assertEqual(s['target_gear']['items'][0]['id'],1)
            with patch('helper.save')as save:review.apply_ret_settings(w,request);save.assert_not_called()

    def test_dashboard_escapes_shared_text_and_omits_private_export(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);sv=root/'WTF/Account/PUBLIC/SavedVariables/GuildSimBeta.lua';sv.parent.mkdir(parents=True)
            data={'guildReview':{'reports':{'Alice-Realm':{'profile':'ret','score':'<script>bad</script>','engine':'d'*40,'generated':time.time(),'received':time.time(),'gear':'0,1,0,0','talents':'<b>','assumptions':'<img>'}}},'privateAccount':'SECRET'}
            sv.write_text('GuildSimBetaDB='+h.lua(data),encoding='utf-8');page=review.write_dashboard(root,root/'state',{'1':{'name':'Example helm'}}).read_text()
            self.assertNotIn('<script>',page);self.assertIn('&lt;script&gt;',page);self.assertNotIn('SECRET',page);self.assertIn('Example helm',page)

class WarriorIntegrationTests(unittest.TestCase):
    def test_native_below_cap_has_no_threat_and_is_assigned_as_tank(self):
        preset=h.read_json(h.BASE/'defaults.json')['prot-warrior'];char={'id':'Player-TANK','name':'Public warrior','class':'warrior','race':'Human','flavor':'forever','level':60,'talents':preset['talentsString'],'gear':preset['equipment']}
        result=h.native({'profile':'prot-warrior','character':char,'duration':30,'iterations':20})
        self.assertFalse(result['baseline']['capEligible']);self.assertEqual(result['baseline']['requiredDefense'],440);self.assertGreater(result['baseline']['defenseDeficit'],0);self.assertNotIn('tps',result['baseline'])
        self.assertEqual(result['request']['raid']['tanks'][0].get('index',0),0);self.assertTrue(result['request']['raid']['parties'][0]['players'][0]['inFrontOfTarget'])
        self.assertEqual(h.profile_for(char),'prot-warrior')

    def test_native_capped_set_receives_threat_damage_and_survival_metrics(self):
        preset=h.read_json(h.BASE/'defaults.json')['prot-warrior']
        ids=[22418,13091,14552,18495,14624,250582,279264,250572,11927,14621,23059,21601,19431,272440,21268,12602,9487]
        char={'id':'Player-CAPPED','name':'Public capped fixture','class':'warrior','race':'Human','flavor':'forever','level':60,'talents':preset['talentsString'],'gear':{'items':[{'id':i}for i in ids]}}
        result=h.native({'profile':'prot-warrior','character':char,'duration':30,'iterations':100,'tank':{'incomingHps':760}})
        self.assertTrue(result['baseline']['capEligible']);self.assertGreater(result['baseline']['tps'],0);self.assertGreater(result['baseline']['dtps'],0);self.assertIn('survival',result['baseline'])

    def test_tank_runner_cache_includes_encounter_and_publishes_defense_gate(self):
        preset=h.read_json(h.BASE/'defaults.json')['prot-warrior']
        char={'id':'Player-TANKCACHE','name':'Public tank cache','class':'warrior','race':'Human','flavor':'forever','level':60,'talents':preset['talentsString'],'gear':preset['equipment']}
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);game=root/'game';addon=game/'Interface/AddOns/GuildSimBeta';addon.mkdir(parents=True);(addon/'.guildsim-owned').write_text('owned');(game/'WTF').mkdir()
            entry={'character':char,'account':'PUBLIC','path':str(root/'WowSimsExporter.lua'),'timestamp':time.time()};runner=h.Runner(h.BASE,root/'state')
            with patch('helper.sv_request',return_value={'tankDuration':30}):
                baseline,rows=runner.run(entry,{'root':str(game),'tank_iterations':20})
                self.assertFalse(baseline['baseline']['capEligible'])
                with patch('helper.native',side_effect=AssertionError('cache not reused')):runner.run(entry,{'root':str(game),'tank_iterations':20})
            stored=h.read_json(addon/'GuildResults.json')[char['id']];self.assertEqual(stored['profile'],'prot-warrior');self.assertEqual(stored['duration'],30);self.assertEqual(stored['tankScenario']['targetLevel'],63)
            calls=[]
            def changed(req,base):calls.append(req);return {'baseline':{'error':'new encounter checked'},'reference':{}}
            with patch('helper.sv_request',return_value={'tankDuration':30,'tankBossDamage':4000}),patch('helper.native',side_effect=changed),self.assertRaisesRegex(ValueError,'new encounter checked'):runner.run(entry,{'root':str(game),'tank_iterations':20})
            self.assertTrue(calls)

    def test_warrior_ui_ranks_eligible_before_uncapped_and_hides_false_tps(self):
        fixture=addon_fixture.AddonTests();lua,ns=fixture.fixture(warrior=True);payload=fixture.payload(lua,True);p=payload['Player-TEST'];p.profile='prot-warrior';p.duration=180
        for b in (p.baseline,p.reference):b.tankModel='native-prot-warrior-1';b.capEligible=False;b.defense=430;b.requiredDefense=440
        p.tankScenario=lua.table_from({'targetLevel':63,'incomingHps':760,'bossDamage':2601,'swingSpeed':2})
        p.rows[1].tankModel='native-prot-warrior-1';p.rows[1].capEligible=False;p.rows[1].defenseDeficit=1;p.rows[1].tps=9999
        p.rows[2]=lua.table_from({'key':'capped','kind':'gear','slot':0,'items':[{'id':2,'name':'Capped helm','quality':3}],'tankModel':'native-prot-warrior-1','capEligible':True,'tps':800,'defense':440,'requiredDefense':440,'stats':{},'missingEffects':{}},recursive=True)
        ns.results=payload;lua.execute('SlashCmdList.GUILDSIMBETA("")');browser=lua.globals().GuildSimBetaBrowser
        self.assertEqual(browser.rows[1].data.key,'capped');self.assertEqual(browser.rows[1].gain.value,'Cap reached');self.assertEqual(browser.rows[2].gain.value,'Not eligible');self.assertNotIn('9999',browser.rows[2].value.value)

if __name__=='__main__':unittest.main()

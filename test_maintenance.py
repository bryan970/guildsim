import unittest
from unittest.mock import patch
import helper as h
import maintenance as m

class MaintenanceTests(unittest.TestCase):
    def test_up_to_date_public_and_local_build_need_no_work(self):
        values=[{'tag_name':h.ENGINE_VERSION,'html_url':'https://github.com/wowsims/forever/releases/latest'},{'object':{'type':'commit','sha':getattr(h,'ENGINE_RELEASE_COMMIT',h.ENGINE_COMMIT)}},{'tag_name':'v'+h.VERSION},{'status':'identical','ahead_by':0}]
        with patch('maintenance.public_json',side_effect=values),patch('maintenance.h.read_json',return_value={'version':h.VERSION}):result=m.check()
        self.assertFalse(result['updateNeeded']);self.assertFalse(result['packagePending']);self.assertFalse(result['localActivationPending'])
    def test_changed_pinned_tag_is_rejected(self):
        values=[{'tag_name':h.ENGINE_VERSION,'html_url':'release'},{'object':{'type':'commit','sha':'0'*40}},{'tag_name':'v'+h.VERSION},{'status':'identical','ahead_by':0}]
        with patch('maintenance.public_json',side_effect=values),patch('maintenance.h.read_json',return_value={'version':h.VERSION}),self.assertRaisesRegex(ValueError,'changed commit'):m.check()
    def test_prepared_unpublished_candidate_is_not_lost(self):
        values=[{'tag_name':h.ENGINE_VERSION,'html_url':'release'},{'object':{'type':'commit','sha':getattr(h,'ENGINE_RELEASE_COMMIT',h.ENGINE_COMMIT)}},{'tag_name':'v0.1.0'},{'status':'identical','ahead_by':0}]
        with patch('maintenance.public_json',side_effect=values),patch('maintenance.h.read_json',return_value={'version':'0.1.0'}):result=m.check()
        self.assertFalse(result['updateNeeded']);self.assertTrue(result['packagePending'])

    def test_merged_database_change_requires_update_without_stable_release(self):
        values=[{'tag_name':h.ENGINE_VERSION,'html_url':'release'},{'object':{'type':'commit','sha':h.ENGINE_RELEASE_COMMIT}},{'tag_name':'v'+h.VERSION},{'status':'ahead','ahead_by':2,'files':[{'filename':'assets/database/db.json'}]}]
        with patch('maintenance.public_json',side_effect=values),patch('maintenance.h.read_json',return_value={'version':h.VERSION}):result=m.check()
        self.assertTrue(result['updateNeeded']);self.assertTrue(result['mergedUpdateNeeded'])
        self.assertIn('assets/database/db.json',result['changedFiles']);self.assertFalse(result['protocolChanged'])

    def test_new_stable_and_merged_changes_both_reach_the_review(self):
        next_version='v'+'.'.join(str(x)for x in [int(h.ENGINE_VERSION[1:].split('.')[0]),int(h.ENGINE_VERSION[1:].split('.')[1]),int(h.ENGINE_VERSION[1:].split('.')[2])+1])
        values=[{'tag_name':next_version,'html_url':'release'},{'object':{'type':'commit','sha':h.ENGINE_RELEASE_COMMIT}},{'tag_name':'v'+h.VERSION},{'status':'ahead','ahead_by':2,'files':[{'filename':'proto/api.proto'},{'filename':'assets/database/db.json'}]},{'files':[{'filename':'assets/database/db.json'}]}]
        with patch('maintenance.public_json',side_effect=values),patch('maintenance.h.read_json',return_value={'version':h.VERSION}):result=m.check()
        self.assertEqual(result['releaseChangedFiles'],['assets/database/db.json'])
        self.assertEqual(result['mergedChangedFiles'],['proto/api.proto','assets/database/db.json'])
        self.assertEqual(result['changedFiles'],['assets/database/db.json','proto/api.proto'])
        self.assertTrue(result['protocolChanged'])

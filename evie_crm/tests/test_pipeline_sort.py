"""Tests for config-driven Evie Pipeline sort modes."""
from odoo.addons.evie_crm.models.crm_lead import EVIE_PIPELINE_SORT_MODE_SPECS
from odoo.tests.common import TransactionCase


class TestEviePipelineSortModes(TransactionCase):

    def test_sort_modes_follow_field_catalogue(self):
        payload = self.env['crm.lead'].evie_pipeline_sort_modes()
        mode_ids = [mode['id'] for mode in payload['modes']]

        self.assertTrue(payload['modes'])
        self.assertEqual(payload['default_id'], 'score_desc')
        self.assertIn('score_desc', mode_ids)
        self.assertIn('created', mode_ids)
        self.assertIn('label_az', mode_ids)

        score_mode = next(mode for mode in payload['modes'] if mode['id'] == 'score_desc')
        self.assertEqual(
            score_mode['orderBy'],
            [
                {'name': 'x_evie_qualification_score', 'asc': False},
                {'name': 'id', 'asc': False},
            ],
        )

        # Catalogue rows whose fields are missing on crm.lead must not appear.
        for spec in EVIE_PIPELINE_SORT_MODE_SPECS:
            if any(field not in self.env['crm.lead']._fields for field in spec['fields']):
                self.assertNotIn(spec['id'], mode_ids)

"""Mirror identity, constraints and editability for lead engagement."""

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase

from odoo.addons.evie_base.models.evie_capsule_link import EVIE_SYNC_CONTEXT_KEY

SYNC = {EVIE_SYNC_CONTEXT_KEY: True}


class TestLeadEngagementMirrors(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Lead = cls.env['crm.lead']
        cls.Plan = cls.env['lead.engagement.plan']
        cls.Knowledge = cls.env['lead.engagement.knowledge']

    def _lead(self):
        return self.Lead.create({'name': 'Jochen Roef', 'type': 'lead'})

    def _plan(self, lead, **kwargs):
        values = {
            'capsule_id': '9001',
            'lead_id': lead.id,
            'status': 'ACTIVE',
            'current_intention': 'Clarify relationship intent',
        }
        values.update(kwargs)
        return self.Plan.with_context(**SYNC).create(values)

    def test_plan_is_sync_created_and_rep_editable(self):
        plan = self._plan(self._lead())
        self.assertEqual(plan.capsule_id, '9001')
        plan.write({'current_intention': 'Secure a partnership next step'})
        self.assertEqual(plan.current_intention, 'Secure a partnership next step')

    def test_local_plan_create_is_refused(self):
        with self.assertRaises(UserError):
            self.Plan.create({'lead_id': self._lead().id, 'status': 'ACTIVE'})

    def test_second_current_plan_is_refused_but_archive_is_allowed(self):
        lead = self._lead()
        first = self._plan(lead)
        with self.assertRaises(ValidationError):
            self._plan(lead, capsule_id='9002')
        first.with_context(**SYNC).write({'active': False})
        second = self._plan(lead, capsule_id='9002')
        self.assertTrue(second.active)

    def test_knowledge_dimension_is_unique_per_plan(self):
        plan = self._plan(self._lead())
        values = {
            'engagement_plan_id': plan.id,
            'dimension_key': 'pain',
            'status': 'CONFIRMED',
            'summary': 'Manual sales work',
        }
        self.Knowledge.with_context(**SYNC).create(values)
        with self.assertRaises(ValidationError):
            self.Knowledge.with_context(**SYNC).create(values)

    def test_knowledge_uses_canonical_order_and_presentation_fields(self):
        plan = self._plan(self._lead())
        values = [
            {'dimension_key': 'next_step', 'dimension_label': 'Next Commitment',
             'dimension_order': 14, 'framework_keys': []},
            {'dimension_key': 'pain', 'dimension_label': 'Business Pain',
             'dimension_order': 2, 'framework_keys': ['spin', 'bant', 'meddpicc']},
        ]
        for value in values:
            self.Knowledge.with_context(**SYNC).create({
                'engagement_plan_id': plan.id,
                'status': 'UNKNOWN',
                **value,
            })
        ordered = self.Knowledge.search([('engagement_plan_id', '=', plan.id)])
        self.assertEqual(
            list(ordered.mapped('dimension_key')), ['pain', 'next_step'])
        self.assertEqual(
            ordered[0].framework_keys, ['spin', 'bant', 'meddpicc'])
        for field_name in ('dimension_label', 'dimension_order', 'framework_keys'):
            self.assertTrue(self.Knowledge._fields[field_name].readonly)
        self.assertFalse(self.Knowledge._fields['summary'].readonly)
        self.assertFalse(self.Knowledge._fields['status'].readonly)
        self.assertFalse(self.Knowledge._fields['structured_value'].readonly)
        self.assertFalse(self.Knowledge._fields['open_question'].readonly)

    def test_system_fields_are_readonly_in_views(self):
        form = self.env['ir.ui.view'].search([
            ('model', '=', 'lead.engagement.knowledge'), ('type', '=', 'form')], limit=1)
        self.assertTrue(form)
        field = self.Knowledge._fields['knowledge_origin']
        self.assertTrue(field.readonly)
        self.assertFalse(self.Knowledge._fields['summary'].readonly)

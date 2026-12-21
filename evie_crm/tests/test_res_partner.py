"""Identity-anchor contract for outbound contact/organisation sync."""
from psycopg2 import IntegrityError
from unittest.mock import patch

from odoo import fields
from odoo.tests.common import TransactionCase


class TestResPartnerAnchor(TransactionCase):

    def test_anchor_field_contract(self):
        partner_model = self.env['res.partner']
        capsule_field = partner_model._fields['x_evie_capsule_id']
        synced_field = partner_model._fields['x_evie_last_synced']
        linkedin_field = partner_model._fields['x_evie_linkedin_url']
        leads_field = partner_model._fields['x_evie_lead_ids']

        self.assertEqual(capsule_field.type, 'char')
        self.assertTrue(capsule_field.index)
        self.assertTrue(capsule_field.readonly)
        self.assertFalse(capsule_field.copy)
        self.assertEqual(synced_field.type, 'datetime')
        self.assertTrue(synced_field.readonly)
        self.assertFalse(synced_field.copy)
        self.assertEqual(linkedin_field.type, 'char')
        self.assertFalse(linkedin_field.readonly)
        self.assertFalse(linkedin_field.copy)
        self.assertTrue(linkedin_field.tracking)
        self.assertEqual(leads_field.type, 'one2many')
        self.assertEqual(leads_field.comodel_name, 'crm.lead')
        self.assertEqual(leads_field.inverse_name, 'partner_id')
        self.assertTrue(hasattr(partner_model, '_x_evie_capsule_id_uniq'))
        self.assertTrue(callable(getattr(partner_model, 'action_evie_open', None)))

    def test_lead_created_from_partner_tab_links_back_to_partner(self):
        """Creating a lead through the Linked leads table sets partner_id."""
        partner = self.env['res.partner'].create({'name': 'Lead owner'})
        with patch(
            'odoo.addons.evie_base.models.evie_webhook.EvieWebhook.post',
            return_value=(True, 'accepted'),
        ):
            partner.write({
                'x_evie_lead_ids': [(0, 0, {'name': 'Created from partner'})],
            })

        self.assertEqual(len(partner.x_evie_lead_ids), 1)
        lead = partner.x_evie_lead_ids
        self.assertEqual(lead.name, 'Created from partner')
        self.assertEqual(lead.partner_id, partner)

    def test_partner_form_has_no_evie_panel(self):
        """The contact's Evie panel moved to the Evie Copilot browser
        extension (odoo-copilot-extension)."""
        self.assertFalse(self.env.ref('evie_crm.view_partner_form_inherit_evie', raise_if_not_found=False))
        arch = self.env['res.partner'].get_view(view_type='form')['arch']
        self.assertNotIn('o_evie_copilot', arch)

    def test_action_evie_add_lead_prefills_partner(self):
        partner = self.env['res.partner'].create({
            'name': 'Ada Person', 'email': 'ada@example.com', 'phone': '+32 470 00 00 00',
        })
        action = partner.action_evie_add_lead()
        self.assertEqual(action['res_model'], 'crm.lead')
        self.assertEqual(action['target'], 'new')
        standard = self.env.ref('crm.crm_lead_view_form')
        self.assertEqual(action['views'], [(standard.id, 'form')])
        ctx = action['context']
        self.assertEqual(ctx['default_partner_id'], partner.id)
        self.assertEqual(ctx['default_contact_name'], 'Ada Person')
        self.assertEqual(ctx['default_email_from'], 'ada@example.com')

        company = self.env['res.partner'].create({'name': 'Acme', 'is_company': True})
        self.assertFalse(company.action_evie_add_lead()['context']['default_contact_name'])

    def test_action_evie_open_refuses_empty_capsule(self):
        partner = self.env['res.partner'].create({'name': 'No capsule yet'})
        with self.assertRaises(Exception):
            partner.action_evie_open('capsule', False)

    def test_person_and_company_anchor_roundtrip(self):
        partners = self.env['res.partner']
        timestamp = fields.Datetime.now()
        person = partners.create({
            'name': 'Evie contact',
            'is_company': False,
            'company_type': 'person',
            'x_evie_capsule_id': '1619',
            'x_evie_last_synced': timestamp,
        })
        company = partners.create({
            'name': 'Evie organisation',
            'is_company': True,
            'company_type': 'company',
            'x_evie_capsule_id': '13',
            'x_evie_last_synced': timestamp,
        })

        for partner, capsule_id, is_company in (
            (person, '1619', False),
            (company, '13', True),
        ):
            found = partners.search([('x_evie_capsule_id', '=', capsule_id)])
            self.assertEqual(found, partner)
            self.assertEqual(found.is_company, is_company)
            self.assertEqual(found.x_evie_last_synced, timestamp)
            replacement = fields.Datetime.now()
            found.write({'x_evie_last_synced': replacement})
            self.assertEqual(found.x_evie_last_synced, replacement)

    def test_copy_clears_both_anchors(self):
        original = self.env['res.partner'].create({
            'name': 'Anchored partner',
            'x_evie_capsule_id': '42',
            'x_evie_last_synced': fields.Datetime.now(),
        })

        copied = original.copy()

        self.assertFalse(copied.x_evie_capsule_id)
        self.assertFalse(copied.x_evie_last_synced)
        self.assertEqual(original.x_evie_capsule_id, '42')

    def test_duplicate_anchor_rejected_but_null_anchors_allowed(self):
        partners = self.env['res.partner']
        partners.create({'name': 'First anchored', 'x_evie_capsule_id': '42'})

        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            partners.create({'name': 'Duplicate anchored', 'x_evie_capsule_id': '42'})

        first_native = partners.create({'name': 'First native'})
        second_native = partners.create({'name': 'Second native'})
        self.assertTrue(first_native.exists())
        self.assertTrue(second_native.exists())
        self.assertFalse(first_native.x_evie_capsule_id)
        self.assertFalse(first_native.x_evie_last_synced)
        self.assertFalse(second_native.x_evie_capsule_id)
        self.assertFalse(second_native.x_evie_last_synced)
        self.assertEqual(
            partners.search_count([('x_evie_capsule_id', '=', '42')]), 1,
        )

    def test_person_and_company_hints_use_shared_partner_channel(self):
        partners = self.env['res.partner']
        with patch(
            'odoo.addons.evie_base.models.evie_webhook.EvieWebhook.post',
            return_value=(True, 'accepted'),
        ) as post:
            person = partners.create({'name': 'Native person', 'is_company': False})
            company = partners.create({'name': 'Native company', 'is_company': True})
            person.evie_notify_partner_upsert()
            company.evie_notify_partner_upsert()

        payloads = [call.args for call in post.call_args_list]
        assert any(
            path == '/partner-upsert' and payload['dc_type'] == 'CRM_CONTACT'
            for path, payload in payloads
        )
        assert any(
            path == '/partner-upsert' and payload['dc_type'] == 'CRM_ORGANISATION'
            for path, payload in payloads
        )

    def test_anchor_write_echo_guard_stays_silent(self):
        partner = self.env['res.partner'].create({'name': 'Anchored person'})
        with patch(
            'odoo.addons.evie_base.models.evie_webhook.EvieWebhook.post',
            return_value=(True, 'accepted'),
        ) as post:
            guarded = partner.with_context(evie_skip_phase_event=True)
            guarded.write({
                'x_evie_capsule_id': '42',
                'x_evie_last_synced': fields.Datetime.now(),
            })
            guarded.evie_notify_partner_upsert()

        post.assert_not_called()
        self.assertEqual(partner.x_evie_capsule_id, '42')

    def test_notification_failure_does_not_roll_back_partner_edit(self):
        partner = self.env['res.partner'].create({'name': 'Before'})
        with patch(
            'odoo.addons.evie_base.models.evie_webhook.EvieWebhook.post',
            return_value=(False, 'unavailable'),
        ):
            partner.write({'name': 'After'})
            partner.evie_notify_partner_upsert()

        self.assertEqual(partner.name, 'After')
        self.assertTrue(self.env['mail.activity'].search_count([
            ('res_model', '=', 'res.partner'),
            ('res_id', '=', partner.id),
        ]))

"""Tests for Evie-owned interaction chatter notes."""
from markupsafe import Markup

from odoo.addons.evie_base.models.evie_health import EXPECTED_FIELDS
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestMailMessageAnchor(TransactionCase):

    def test_capsule_anchor_contract(self):
        message_model = self.env['mail.message']
        field = message_model._fields['x_evie_capsule_id']

        self.assertEqual(field.type, 'integer')
        self.assertTrue(field.index)
        self.assertTrue(field.readonly)
        self.assertFalse(field.copy)
        self.assertTrue(hasattr(message_model, '_x_evie_capsule_id_uniq'))

    def test_post_adopts_one_internal_note_per_capsule(self):
        lead = self.env['crm.lead'].create({'name': 'Interaction lead', 'type': 'lead'})
        activity_count = self.env['mail.activity'].search_count([])
        message_model = self.env['mail.message']

        message_id = message_model.evie_post_interaction(
            'crm.lead', lead.id, 101, '<p>Hello</p>',
        )
        adopted_id = message_model.evie_post_interaction(
            'crm.lead', lead.id, 101, '<p>Hello</p>',
        )

        self.assertEqual(message_id, adopted_id)
        message = message_model.browse(message_id)
        self.assertEqual(message.model, 'crm.lead')
        self.assertEqual(message.res_id, lead.id)
        self.assertEqual(message.x_evie_capsule_id, 101)
        self.assertEqual(message.subtype_id, self.env.ref('mail.mt_note'))
        # HTML must be stored as Markup, not escaped tags (&lt;p&gt;…).
        self.assertEqual(message.body, Markup('<p>Hello</p>'))
        self.assertNotIn('&lt;p&gt;', str(message.body))
        self.assertEqual(
            message_model.search_count([('x_evie_capsule_id', '=', 101)]), 1,
        )
        self.assertEqual(self.env['mail.activity'].search_count([]), activity_count)

    def test_post_supports_partner_owner(self):
        partner = self.env['res.partner'].create({'name': 'Interaction contact'})

        message_id = self.env['mail.message'].evie_post_interaction(
            'res.partner', partner.id, 102, '<p>Contact note</p>',
        )

        message = self.env['mail.message'].browse(message_id)
        self.assertEqual(message.model, 'res.partner')
        self.assertEqual(message.res_id, partner.id)

    def test_update_reuses_note_and_delete_leaves_unrelated_messages(self):
        lead = self.env['crm.lead'].create({'name': 'Lifecycle lead', 'type': 'lead'})
        messages = self.env['mail.message']
        message_id = messages.evie_post_interaction(
            'crm.lead', lead.id, 103, '<p>Preview</p>',
        )
        unrelated = lead.message_post(body='<p>Independent reply</p>',
                                      subtype_xmlid='mail.mt_note')

        updated_id = messages.evie_update_interaction(
            message_id, 103, 'crm.lead', lead.id, '<p>Full message</p>',
        )
        self.assertEqual(updated_id, message_id)
        self.assertEqual(
            messages.browse(message_id).body, Markup('<p>Full message</p>'),
        )

        self.assertTrue(messages.evie_delete_interaction(
            message_id, 103, 'crm.lead', lead.id,
        ))
        self.assertFalse(messages.browse(message_id).exists())
        self.assertTrue(unrelated.exists())
        self.assertFalse(messages.evie_delete_interaction(
            message_id, 103, 'crm.lead', lead.id,
        ))

    def test_mutation_refuses_unrelated_message_and_other_owner(self):
        lead = self.env['crm.lead'].create({'name': 'First lead', 'type': 'lead'})
        other = self.env['crm.lead'].create({'name': 'Other lead', 'type': 'lead'})
        messages = self.env['mail.message']
        unrelated = lead.message_post(body='<p>Not Evie owned</p>',
                                      subtype_xmlid='mail.mt_note')
        owned_id = messages.evie_post_interaction(
            'crm.lead', lead.id, 104, '<p>Owned</p>',
        )

        with self.assertRaises(UserError):
            messages.evie_update_interaction(
                unrelated.id, 999, 'crm.lead', lead.id, '<p>Changed</p>',
            )
        with self.assertRaises(UserError):
            messages.evie_delete_interaction(
                unrelated.id, 999, 'crm.lead', lead.id,
            )
        with self.assertRaises(UserError):
            messages.evie_delete_interaction(
                owned_id, 104, 'crm.lead', other.id,
            )

        self.assertIn('Not Evie owned', unrelated.body)
        self.assertTrue(messages.browse(owned_id).exists())

    def test_health_and_least_privilege_contract(self):
        self.assertIn(
            'x_evie_capsule_id', EXPECTED_FIELDS['evie_crm']['mail.message'],
        )
        user = self.env['res.users'].create({
            'name': 'Interaction integration user',
            'login': 'interaction-integration-user',
            'group_ids': [(6, 0, [self.env.ref('sales_team.group_sale_salesman').id])],
        })
        lead = self.env['crm.lead'].create({'name': 'Restricted lead', 'type': 'lead'})
        messages = self.env['mail.message'].with_user(user)

        message_id = messages.evie_post_interaction(
            'crm.lead', lead.id, 105, '<p>Restricted</p>',
        )
        self.assertEqual(
            self.env['mail.message'].browse(message_id).author_id,
            user.partner_id,
        )
        self.assertEqual(messages.evie_update_interaction(
            message_id, 105, 'crm.lead', lead.id, '<p>Updated</p>',
        ), message_id)
        self.assertTrue(messages.evie_delete_interaction(
            message_id, 105, 'crm.lead', lead.id,
        ))

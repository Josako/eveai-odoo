"""Identity-anchor contract for outbound contact/organisation sync."""
from psycopg2 import IntegrityError

from odoo import fields
from odoo.tests.common import TransactionCase


class TestResPartnerAnchor(TransactionCase):

    def test_anchor_field_contract(self):
        partner_model = self.env['res.partner']
        capsule_field = partner_model._fields['x_evie_capsule_id']
        synced_field = partner_model._fields['x_evie_last_synced']

        self.assertEqual(capsule_field.type, 'char')
        self.assertTrue(capsule_field.index)
        self.assertTrue(capsule_field.readonly)
        self.assertFalse(capsule_field.copy)
        self.assertEqual(synced_field.type, 'datetime')
        self.assertTrue(synced_field.readonly)
        self.assertFalse(synced_field.copy)
        self.assertTrue(hasattr(partner_model, '_x_evie_capsule_id_uniq'))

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

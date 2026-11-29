"""Evie-owned identity anchors for outbound contact/organisation sync."""
from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    x_evie_capsule_id = fields.Char(
        string='Evie Capsule ID',
        index=True,
        copy=False,
        readonly=True,
        help="ID of the linked Evie CRM_CONTACT or CRM_ORGANISATION "
             "Data Capsule (source-of-truth coupling).",
    )
    x_evie_last_synced = fields.Datetime(
        string='Evie Last Synced',
        copy=False,
        readonly=True,
        help="Timestamp of the last Evie → Odoo sync for this record.",
    )

    # One partner per capsule. Native partners without an anchor (NULL)
    # remain unaffected; Evie adopts on this constraint after a create race.
    _x_evie_capsule_id_uniq = models.Constraint(
        'unique(x_evie_capsule_id)',
        'A partner linked to this Evie Capsule already exists.',
    )

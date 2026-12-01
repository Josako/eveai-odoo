"""Partner anchors and inbound upsert notification hooks."""
from odoo import _, fields, models


EVIE_SYNC_CONTEXT_KEY = 'evie_skip_phase_event'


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

    def evie_notify_partner_upsert(self):
        """Send person/company upsert hints without risking the user transaction."""
        if self.env.context.get(EVIE_SYNC_CONTEXT_KEY):
            return
        for partner in self:
            capsule_type = 'CRM_ORGANISATION' if partner.is_company else 'CRM_CONTACT'
            ok, detail = self.env['evie.webhook'].post('/partner-upsert', {
                'capsule_id': partner.x_evie_capsule_id or None,
                'odoo_partner_id': partner.id,
                'dc_type': capsule_type,
            })
            if not ok and detail != 'not_configured':
                partner.activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=self.env.user.id,
                    note=_('Evie: notifying the partner change failed (%s). '
                           'The reconciliation sweep remains the backstop.') % detail,
                )

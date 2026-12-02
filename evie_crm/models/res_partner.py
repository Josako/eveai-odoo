"""Partner anchors, Evie tab fields and inbound upsert notification hooks."""
from odoo import _, fields, models
from odoo.addons.evie_base.tools import evie_open_action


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
    x_evie_linkedin_url = fields.Char(
        string='LinkedIn URL',
        copy=False,
        tracking=True,
        help="LinkedIn profile or company page. Mirrored with Evie "
             "(both directions, last-write-wins): rep edits are tracked "
             "and sync back to the CRM_CONTACT or CRM_ORGANISATION capsule.",
    )
    # All crm.lead rows linked via partner_id (leads and opportunities).
    # Distinct from CRM's opportunity_ids, which is opportunity-typed only.
    x_evie_lead_ids = fields.One2many(
        'crm.lead',
        'partner_id',
        string='Linked Leads',
        help="Leads and opportunities linked to this contact or company "
             "via the native partner_id field.",
    )

    # One partner per capsule. Native partners without an anchor (NULL)
    # remain unaffected; Evie adopts on this constraint after a create race.
    _x_evie_capsule_id_uniq = models.Constraint(
        'unique(x_evie_capsule_id)',
        'A partner linked to this Evie Capsule already exists.',
    )

    def action_evie_open(self, kind, reference):
        """Open-in-Evie dispatcher for the partner Evie tab (evie_link widget)."""
        self.ensure_one()
        return evie_open_action(self.env, kind, reference)

    def action_evie_add_lead(self):
        """Header button on the Linked leads table: Odoo's lead form, pre-filled."""
        self.ensure_one()
        view = self.env.ref('crm.crm_lead_view_form')
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._('New lead'),
            'res_model': 'crm.lead',
            'view_mode': 'form',
            'views': [(view.id, 'form')],
            'target': 'new',
            'context': {
                'default_partner_id': self.id,
                'default_type': 'lead',
                'default_contact_name': self.name if not self.is_company else False,
                'default_email_from': self.email,
                'default_phone': self.phone,
            },
        }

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

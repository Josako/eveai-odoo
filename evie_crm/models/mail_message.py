"""Evie interaction anchor and guarded chatter operations."""
from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class MailMessage(models.Model):
    _inherit = 'mail.message'

    x_evie_capsule_id = fields.Integer(
        string='Evie Interaction Capsule ID',
        index=True,
        copy=False,
        readonly=True,
        help='ID of the Evie CRM_INTERACTION capsule projected to this note.',
    )

    _x_evie_capsule_id_uniq = models.Constraint(
        'unique(x_evie_capsule_id)',
        'An Odoo message with this Evie interaction capsule already exists.',
    )

    @api.model
    def _evie_interaction_owner(self, res_model, res_id):
        """Return an accessible lead or partner owner for an interaction."""
        if res_model not in {'crm.lead', 'res.partner'}:
            raise UserError(_('Evie interactions support only CRM leads and contacts.'))
        owner = self.env[res_model].browse(int(res_id)).exists()
        if not owner:
            raise UserError(_('The interaction owner does not exist.'))
        return owner

    @api.model
    def _evie_owned_message(self, capsule_id, res_model, res_id):
        """Return the uniquely anchored message and validate its owner."""
        message = self.sudo().search(
            [('x_evie_capsule_id', '=', int(capsule_id))], limit=1,
        )
        if message and (message.model != res_model or message.res_id != int(res_id)):
            raise UserError(_('The anchored interaction belongs to another owner.'))
        return message

    @api.model
    def evie_post_interaction(self, res_model, res_id, capsule_id, body):
        """Adopt or post one anchored internal note in a single transaction."""
        owner = self._evie_interaction_owner(res_model, res_id)
        existing = self._evie_owned_message(capsule_id, res_model, res_id)
        if existing:
            return existing.id
        # The owner ACL is checked above. Elevate only this narrow note
        # operation; retain the integration user as the visible author.
        # Odoo 19 escapes plain str bodies — pass Markup so the rendered
        # HTML from Evie (subject + markdown content) is stored as HTML,
        # not as visible tags in the lead chatter.
        message = owner.sudo().message_post(
            body=Markup(body or ''),
            author_id=self.env.user.partner_id.id,
            subtype_xmlid='mail.mt_note',
        )
        message.sudo().write({'x_evie_capsule_id': int(capsule_id)})
        return message.id

    @api.model
    def _evie_message_for_mutation(self, message_id, capsule_id, res_model, res_id):
        """Resolve a mutation target, refusing an unanchored remote id."""
        message = self._evie_owned_message(capsule_id, res_model, res_id)
        if message:
            return message
        if self.sudo().browse(int(message_id)).exists():
            raise UserError(_('The remote message has no matching Evie interaction anchor.'))
        return self

    @api.model
    def evie_update_interaction(self, message_id, capsule_id, res_model, res_id, body):
        """Update the body of one owned note; return false when it is gone."""
        self._evie_interaction_owner(res_model, res_id)
        message = self._evie_message_for_mutation(
            message_id, capsule_id, res_model, res_id,
        )
        if not message:
            return False
        message.sudo().write({'body': Markup(body or '')})
        return message.id

    @api.model
    def evie_delete_interaction(self, message_id, capsule_id, res_model, res_id):
        """Delete one owned note, treating an absent message as success."""
        message = self._evie_message_for_mutation(
            message_id, capsule_id, res_model, res_id,
        )
        if not message:
            return False
        message.sudo().unlink()
        return True

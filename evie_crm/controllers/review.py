"""Authenticated Odoo entry point for one historical CRM Fact ChangeSet."""
from odoo import _, http
from odoo.exceptions import UserError
from odoo.http import request


class EvieCrmFactReviewController(http.Controller):
    """Exchange lead write access for a fresh, scoped Evie review URL."""

    @http.route(
        '/evie_crm/review/<int:lead_id>/<string:change_set_id>',
        type='http', auth='user', methods=['GET'], website=False,
    )
    def open_change_set(self, lead_id, change_set_id):
        """Check the lead, assert the user and redirect to the Evie popup."""
        lead = request.env['crm.lead'].with_context(
            active_test=False).browse(lead_id).exists()
        if not lead:
            raise UserError(_('The lead no longer exists.'))
        lead.check_access('write')
        capsule_id = lead.x_evie_capsule_id
        if not capsule_id:
            raise UserError(_('This lead is not linked to Evie yet.'))

        user = request.env.user
        ok, data = request.env['evie.webhook'].post_for_json('/view-token', {
            'kind': 'change_set',
            'change_set_id': change_set_id,
            'capsule_id': capsule_id,
            'user': {
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'lang': user.lang,
            },
        })
        if not ok:
            raise UserError(_('Could not open the Evie review (%s).') % data)
        return request.redirect(data['view_url'], local=False)

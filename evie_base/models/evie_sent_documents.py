"""Server-side read proxy for the lead's sent-document history."""

import logging

from odoo import api, models
from odoo.addons.evie_base.tools import evie_record_capsule_id

_logger = logging.getLogger(__name__)


class EvieSentDocuments(models.AbstractModel):
    _name = 'evie.sent.documents'
    _description = 'Evie Sent Document History'

    @api.model
    def get_documents(self, res_model, res_id, capsule_id_field=None):
        """Return successful email-delivery documents without causing writes."""
        capsule_id = evie_record_capsule_id(
            self.env, res_model, res_id, capsule_id_field)
        if not capsule_id:
            return {'ok': True, 'documents': [], 'linked': False}
        ok, data = self.env['evie.webhook'].get_for_json(
            '/lead-sent-documents', params={'capsule_id': str(capsule_id)})
        if not ok:
            _logger.warning(
                'Evie sent-document history failed for lead capsule %s: %s',
                capsule_id, data)
            return {'ok': False, 'documents': [], 'linked': True}
        return {
            'ok': bool(data.get('ok', True)),
            'documents': data.get('documents') or [],
            'linked': True,
        }

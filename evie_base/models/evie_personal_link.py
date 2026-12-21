"""Server-side outreach destination choices for the activity form.

Fetches the preference choices from Evie on demand, without minting tracked
aliases. The lead's personal-link copy widget moved out of Odoo with the
lead's Evie panel (odoo-copilot-extension). Failures return ``ok: False`` so
forms keep working.
"""

import logging

from odoo import api, models

_logger = logging.getLogger(__name__)


class EviePersonalLink(models.AbstractModel):
    _name = 'evie.personal.link'
    _description = 'Evie Personal Outreach Link'

    @api.model
    def get_destination_options(self, capsule_id=None):
        """Return preference choices without minting tracked aliases."""
        params = ({'capsule_id': str(capsule_id)} if capsule_id else {})
        ok, data = self.env['evie.webhook'].get_for_json(
            '/outreach-destination-options', params=params)
        if not ok:
            _logger.warning('Evie destination options fetch failed: %s', data)
            return {'ok': False, 'message': str(data)}
        return {'ok': True,
                'destinations': data.get('destinations') or [],
                'effective_value': data.get('effective_value') or ''}

# -*- coding: utf-8 -*-
"""Broadcast Evie result-ready invalidations to open Odoo clients.

One channel (``evie_refresh``) + one notification type
(``evie_refresh/changed``). Any open form or Evie widget that matches
``res_model`` / ``res_id`` reloads — no per-feature refresh wiring.
"""

from odoo import api, models

BUS_CHANNEL = 'evie_refresh'
BUS_TYPE = 'evie_refresh/changed'


class EvieRefresh(models.AbstractModel):
    _name = 'evie.refresh'
    _description = 'Evie client refresh broadcast'

    @api.model
    def _notify_changed(self, records, reason='generic', scopes=None, **extra):
        """Tell open browsers that Evie has a fresh result for these records.

        ``scopes`` is a hint (``record``, ``actions``, ``documents``,
        ``urls``, ``transcript``); listeners decide what to reload.
        """
        if not records:
            return
        scope_list = list(scopes or ['record'])
        Bus = self.env['bus.bus'].sudo()
        for record in records:
            if not record or not record.id:
                continue
            payload = {
                'reason': reason,
                'res_model': record._name,
                'res_id': record.id,
                'scopes': scope_list,
            }
            for key, value in extra.items():
                if value is not None:
                    payload[key] = value
            Bus._sendone(BUS_CHANNEL, BUS_TYPE, payload)

# -*- coding: utf-8 -*-
"""After chatter Schedule/Save, open the activity form instead of closing.

Chatter uses ``mail.activity.schedule``; a non-dict button return becomes
``act_window_close``. For a single lead activity, open that form so Evie
write-back can refresh it in place via ``evie_refresh``.
"""

from odoo import _, models


class MailActivitySchedule(models.TransientModel):
    _inherit = 'mail.activity.schedule'

    def action_schedule_activities(self):
        activities = self._action_schedule_activities()
        if (
            len(activities) == 1
            and activities.res_model == 'crm.lead'
            and activities.res_id
        ):
            view = self.env.ref('mail.mail_activity_view_form_popup')
            return {
                'type': 'ir.actions.act_window',
                'name': _('Activity'),
                'res_model': 'mail.activity',
                'res_id': activities.id,
                'view_mode': 'form',
                'views': [(view.id, 'form')],
                'target': 'new',
                'context': {
                    'dialog_size': 'large',
                    'form_view_initial_mode': 'edit',
                },
            }
        return {'type': 'ir.actions.act_window_close'}

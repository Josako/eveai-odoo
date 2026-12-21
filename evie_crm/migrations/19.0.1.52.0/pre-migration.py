"""Remove the lead and contact Evie copilot views' extensions before
19.0.1.52.0 loads (odoo-copilot-extension).

The lead and contact copilots moved to the Evie Copilot browser extension,
so ``evie_crm.crm_lead_view_form_inherit_evie`` and
``evie_crm.view_partner_form_inherit_evie`` leave the module data and Odoo
drops them at the end of the upgrade. Views of other modules (evie_meetings,
evie_lead_engagement, evie_marketing_initiative) and any local
customisation extend that view with xpaths into its groups; left in place
they would make the upgrade fail or keep the panel alive. They are removed
here first, deepest first, with their ir.model.data entries, so the order
in which the Evie modules upgrade does not matter.

Raw SQL on purpose: at pre-migration time the module's models are not yet
in the registry (same reason as the 19.0.1.34.0 pre-migration).
"""

import logging

_logger = logging.getLogger(__name__)


PANEL_VIEWS = ('crm_lead_view_form_inherit_evie', 'view_partner_form_inherit_evie')


def migrate(cr, version):
    for name in PANEL_VIEWS:
        _remove_extensions(cr, name)


def _remove_extensions(cr, name):
    cr.execute(
        """
        SELECT res_id FROM ir_model_data
         WHERE module = 'evie_crm' AND name = %s AND model = 'ir.ui.view'
        """,
        (name,),
    )
    row = cr.fetchone()
    if not row:
        return
    cr.execute(
        """
        WITH RECURSIVE children(id, depth) AS (
            SELECT id, 1 FROM ir_ui_view WHERE inherit_id = %s
            UNION ALL
            SELECT v.id, c.depth + 1 FROM ir_ui_view v JOIN children c ON v.inherit_id = c.id
        )
        SELECT id FROM children ORDER BY depth DESC
        """,
        (row[0],),
    )
    view_ids = [view_id for (view_id,) in cr.fetchall()]
    if not view_ids:
        return
    cr.execute(
        "DELETE FROM ir_model_data WHERE model = 'ir.ui.view' AND res_id = ANY(%s)",
        (view_ids,),
    )
    for view_id in view_ids:
        cr.execute("DELETE FROM ir_ui_view WHERE id = %s", (view_id,))
    _logger.info(
        "evie_crm 19.0.1.52.0: removed %s view(s) extending %s", len(view_ids), name)

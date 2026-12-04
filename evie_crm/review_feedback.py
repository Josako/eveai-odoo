"""Pure helpers for safe CRM Fact review feedback in Odoo chatter."""
from urllib.parse import quote

from markupsafe import Markup

CRM_FACT_ACTION = 'CONSOLIDATE_CRM_FACTS_ACTION'


def build_crm_fact_review_link(lead, label):
    """Return a safe link to the exact ChangeSet created by this lead action."""
    change_set_id = getattr(lead, 'x_evie_action_change_set_id', '') or ''
    if (getattr(lead, 'x_evie_action_type', '') != CRM_FACT_ACTION
            or not change_set_id
            or not (getattr(lead, 'x_evie_action_change_set_count', 0) or 0) > 0):
        return Markup('')
    url = f'/evie_crm/review/{int(lead.id)}/{quote(str(change_set_id), safe="")}'
    return Markup(
        '<p><a class="o_evie_crm_fact_review_link" href="{}" '
        'target="_blank" rel="noopener noreferrer">{}</a></p>'
    ).format(url, label)

"""Mirror for the current LEAD_ENGAGEMENT_PLAN capsule."""

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

STATUS_SELECTION = [
    ('ACTIVE', 'Active'),
    ('COMPLETED', 'Completed'),
    ('DISCONTINUED', 'Discontinued'),
]


class CrmLeadEngagement(models.Model):
    _inherit = 'crm.lead'

    engagement_plan_ids = fields.One2many(
        'lead.engagement.plan', 'lead_id', string='Engagement Plans')


class LeadEngagementPlan(models.Model):
    _name = 'lead.engagement.plan'
    _description = 'Evie Lead Engagement Plan'
    _inherit = ['evie.capsule.link', 'mail.thread']
    _order = 'write_date desc'

    lead_id = fields.Many2one(
        'crm.lead', string='Lead', required=True, index=True,
        ondelete='restrict', readonly=True)
    status = fields.Selection(STATUS_SELECTION, readonly=True, tracking=True)
    current_intention = fields.Text(string='Current Intention', tracking=True)
    intention_origin = fields.Selection(
        [('USER', 'Representative'), ('SUGGESTED', 'Suggested')], readonly=True)
    intention_context = fields.Text(string='Intention Rationale')
    playbook_ids = fields.Many2many(
        'meeting.template', string='Selected Playbooks')
    playbook_selection_origin = fields.Selection(
        [('SYSTEM_DEFAULT', 'Tenant default'), ('REPRESENTATIVE', 'Representative')],
        readonly=True)
    knowledge_item_ids = fields.One2many(
        'lead.engagement.knowledge', 'engagement_plan_id', string='Customer Knowledge')
    last_consolidated_at = fields.Datetime(readonly=True)
    last_consolidation_run_id = fields.Integer(readonly=True)
    revision = fields.Integer(readonly=True)
    active = fields.Boolean(default=True)

    @api.constrains('lead_id', 'active')
    def _check_single_current_plan_per_lead(self):
        for plan in self:
            if plan.active and self.search_count([
                ('lead_id', '=', plan.lead_id.id),
                ('active', '=', True),
                ('id', '!=', plan.id),
            ]):
                raise ValidationError(_(
                    'This lead already has an active engagement plan.'))

"""Mirror for one canonical LEAD_KNOWLEDGE_ITEM capsule."""

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

STATUS_SELECTION = [
    ('UNKNOWN', 'Unknown'),
    ('PARTIAL', 'Partial'),
    ('CONFIRMED', 'Confirmed'),
    ('CONTRADICTED', 'Contradicted'),
    ('STALE', 'Stale'),
    ('NOT_RELEVANT', 'Not relevant'),
]


class LeadEngagementKnowledge(models.Model):
    _name = 'lead.engagement.knowledge'
    _description = 'Evie Lead Knowledge Item'
    _inherit = ['evie.capsule.link', 'mail.thread']
    _order = 'dimension_order, dimension_key, id'

    engagement_plan_id = fields.Many2one(
        'lead.engagement.plan', string='Engagement Plan', required=True,
        index=True, ondelete='restrict', readonly=True)
    dimension_key = fields.Char(string='Canonical Dimension', readonly=True)
    dimension_label = fields.Char(string='Dimension Label', readonly=True)
    dimension_order = fields.Integer(string='Canonical Position', readonly=True)
    framework_keys = fields.Json(string='Framework Membership', readonly=True)
    status = fields.Selection(STATUS_SELECTION, tracking=True)
    summary = fields.Text(string='Current Distillate', tracking=True)
    structured_value = fields.Text(string='Structured Value')
    knowledge_origin = fields.Selection(
        [('CUSTOMER_CONFIRMED', 'Customer confirmed'),
         ('REPORTED', 'Reported'), ('INFERRED', 'Inferred'),
         ('REP_CONFIRMED', 'Representative confirmed')], readonly=True)
    open_question = fields.Text(string='Open Question')
    curation_status = fields.Selection(
        [('SYSTEM_CURRENT', 'System current'),
         ('REP_CORRECTED', 'Representative corrected'),
         ('CONTESTED', 'Contested')], readonly=True)
    evidence_summary = fields.Text(string='Evidence', readonly=True)
    evidence_capsule_id = fields.Integer(
        string='Primary Evidence Capsule', readonly=True)
    framework_lens = fields.Text(string='Framework Lenses', readonly=True)
    last_evidence_at = fields.Datetime(readonly=True)
    last_confirmed_at = fields.Datetime(readonly=True)
    last_consolidated_at = fields.Datetime(readonly=True)
    revision = fields.Integer(readonly=True)
    active = fields.Boolean(default=True)

    @api.constrains('engagement_plan_id', 'dimension_key', 'active')
    def _check_unique_dimension_per_plan(self):
        for item in self:
            if item.active and self.search_count([
                ('engagement_plan_id', '=', item.engagement_plan_id.id),
                ('dimension_key', '=', item.dimension_key),
                ('active', '=', True),
                ('id', '!=', item.id),
            ]):
                raise ValidationError(_(
                    'This engagement plan already has that canonical dimension.'))

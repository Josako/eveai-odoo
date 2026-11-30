"""Read-only mirror model for CAPTURE_FORM capsules (odoo-marketing-adapter).

Form definitions are Evie-master (``out`` only): Odoo shows the definition
collapsed by default (HTML ``<details>``, no dialog-closing button). No
chatter — every field is outbound-only, so there are no inbound warnings
to post.
"""

import json
import markupsafe

from odoo import api, fields, models


class MarketingCaptureForm(models.Model):
    _name = 'marketing.capture.form'
    _description = 'Evie Capture Form'
    _inherit = ['evie.capsule.link']
    _order = 'name'

    name = fields.Char(string='Name', readonly=True)
    status = fields.Selection(
        [('draft', 'Draft'), ('active', 'Active'), ('archived', 'Archived')],
        string='Status', readonly=True)
    definition = fields.Text(
        string='Form Definition', readonly=True,
        help='Form definition as JSON (edited in Evie).')
    consent_text = fields.Text(string='Consent Text', readonly=True)

    channel_ids = fields.One2many(
        'marketing.initiative.channel', 'capture_form_id',
        string='Used by Channels', readonly=True)

    #: Collapsed JSON via ``<details>`` — expands in-place, no server action.
    definition_collapsed = fields.Html(
        string='Form Definition Preview', compute='_compute_definition_collapsed',
        sanitize=False)

    active = fields.Boolean(default=True)

    @api.depends('definition')
    def _compute_definition_collapsed(self):
        for form in self:
            form.definition_collapsed = form._definition_collapsed_html()

    def _definition_collapsed_html(self):
        self.ensure_one()
        raw = self.definition or ''
        if isinstance(raw, (list, dict)):
            raw = json.dumps(raw, indent=2, ensure_ascii=False)
        elif isinstance(raw, str) and raw.strip():
            try:
                raw = json.dumps(json.loads(raw), indent=2, ensure_ascii=False)
            except (TypeError, ValueError, json.JSONDecodeError):
                pass
        else:
            raw = ''
        if not raw:
            return markupsafe.Markup(
                '<p class="text-muted mb-0">No form definition yet — edit in Evie.</p>')
        return markupsafe.Markup(
            '<details class="o_evie_form_json">'
            '<summary class="o_evie_form_json__toggle">'
            '<i class="fa fa-code" aria-hidden="true"></i>'
            '<span>Show form definition (JSON)</span>'
            '<i class="fa fa-chevron-down o_evie_form_json__chevron" aria-hidden="true"></i>'
            '</summary>'
            f'<pre class="o_evie_form_json__pre">{markupsafe.escape(str(raw))}</pre>'
            '<p class="o_evie_form_json__hint">Edit the form in Evie — this JSON is read-only here.</p>'
            '</details>'
        )

    def action_open_in_evie(self):
        """Open this capture form capsule in Evie (edit the definition there)."""
        self.ensure_one()
        if not self.capsule_id:
            return False
        return self.action_evie_open('capsule', self.capsule_id)

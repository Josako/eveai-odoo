"""Evie health/diagnostic surface.

Exposes a machine-readable status that the Evie platform queries via the
Odoo API (JSON-2) to verify a tenant's Odoo side: which ``evie_*`` modules
are installed at which version, and whether the fields/models the integration
requires actually exist. This doubles as the deployment-tier detector:
no ``evie_base`` installed → the tenant is not on Tier 1.

NOTE: EXPECTED_FIELDS below is kept in evie_base but describes the contract
of the vertical modules — bump it together with the vertical's fields.
"""

import logging

from odoo import api, models

_logger = logging.getLogger(__name__)

#: Fields the integration expects per model, per providing module.
#: ``evie_crm`` keeps its own contract; evie_base reports what is installed.
EXPECTED_MODELS = {
    # evie_base is always installed (the health surface lives there), so
    # listing it here never reports a missing module — it keys the model
    # and field contract of evie_base itself (the shared language map
    # relocated from evie_crm, odoo-user-preferences-sync).
    'evie_base': ['evie.language_map'],
    'evie_crm': ['evie.phase_stage_map', 'evie.activity_type_map'],
    # Mirror models (evie_marketing_initiative 19.0.1.0.0,
    # odoo-marketing-adapter)
    'evie_marketing_initiative': [
        'marketing.initiative',
        'marketing.initiative.channel',
        'marketing.capture.form',
        'marketing.capture',
        'marketing.initiative.cost',
    ],
    # Mirror models (evie_meeting_planning 19.0.1.0.0,
    # add-odoo-meeting-library-sync)
    'evie_meeting_planning': [
        'objective.template',
        'meeting.template',
        'meeting.plan',
        'meeting.objective',
    ],
    'evie_lead_engagement': [
        'lead.engagement.plan',
        'lead.engagement.knowledge',
    ],
}
EXPECTED_AUTOMATIONS = {
    'evie_crm': [
        'automation_evie_partner_created',
        'automation_evie_partner_updated',
    ],
}


EXPECTED_FIELDS = {
    # res.users preference extension (evie_base 19.0.1.20.0,
    # odoo-user-preferences-sync)
    'evie_base': {
        'res.users': [
            'x_evie_booking_page_url',
            'x_evie_email_signature_html',
        ],
    },
    'evie_crm': {
        'crm.lead': [
            'x_evie_capsule_id',
            'x_evie_phase',
            'x_evie_last_synced',
            # Lead context (evie_crm 19.0.1.1.0, extend-odoo-lead-sync-1)
            'x_evie_source',
            'x_evie_linkedin_url',
            'x_evie_qualification_score',
            'x_evie_report_doc_version_id',
            'x_evie_rationale_doc_version_id',
            # Action lifecycle (evie_crm 19.0.1.4.0, odoo-capsule-actions)
            'x_evie_action_status',
            'x_evie_action_message',
            # CRM review result (evie_crm 19.0.1.50.0)
            'x_evie_action_type',
            'x_evie_action_change_set_id',
            'x_evie_action_change_set_count',
            # Mirrored language (evie_crm 19.0.1.13.0, crm-sync-polish)
            'x_evie_language',
            # Dynamic preferred outreach destination (landing-page-improvement)
            'x_evie_outreach_link_target',
        ],
        # Outbound contacts and organisations (evie_crm 19.0.1.47.0,
        # contact-organisation-sync-problem); LinkedIn (19.0.1.49.0)
        'res.partner': [
            'x_evie_capsule_id',
            'x_evie_last_synced',
            'x_evie_linkedin_url',
        ],
        # Activities (evie_crm 19.0.1.6.0, add-crm-activity-sync)
        'mail.activity': [
            'x_evie_capsule_id',
            'x_evie_activity_type',
            # Outcome sync (evie_crm 19.0.1.7.0, add-activity-sequences)
            'x_evie_outcome',
            # Last-synced anchor (evie_crm 19.0.1.10.0, odoo-evie-form-branding)
            'x_evie_last_synced',
            # Editable activity destination override (CRM_ACTIVITY sync 1.10.0)
            'x_evie_outreach_link_target',
            # Email envelope subjects (evie_crm 19.0.1.39.0)
            'x_evie_proposed_subject',
            'x_evie_final_subject',
            # Derived internal preparation (evie_crm 19.0.1.41.0)
            'x_evie_preparation_content',
        ],
        # Provider-neutral delivery idempotency (evie_crm 19.0.1.40.0)
        'mail.mail': [
            'x_evie_delivery_key',
        ],
        # Outbound interaction chatter projection (evie_crm 19.0.1.42.0)
        'mail.message': [
            'x_evie_capsule_id',
        ],
    },
    # crm.lead extension (evie_marketing_initiative 19.0.1.0.0,
    # odoo-marketing-adapter)
    'evie_lead_engagement': {
        'lead.engagement.knowledge': [
            'dimension_label',
            'dimension_order',
            'framework_keys',
        ],
    },
    'evie_marketing_initiative': {
        'crm.lead': [
            'initiative_id',
            'initiative_channel_id',
            'capture_id',
            'capture_score',
            'utm_term',
            'utm_content',
        ],
    },
}


class EvieHealth(models.AbstractModel):
    """Health surface, callable via the API as ``evie.health.get_status``."""

    _name = 'evie.health'
    _description = 'Evie Integration Health'

    @api.model
    def get_status(self, integration_service_id=None):
        """Return module versions and contract presence.

        ``integration_service_id`` is the integration identity handshake
        (integration-run-attention-audit): Evie passes its integration
        service id with the health check; the module persists it as
        ``evie.integration_service_id`` so action executions can carry it
        as audit metadata. The response always includes ``database_uuid``
        so Evie can key the identity to this exact database (a restored or
        duplicated database re-handshakes on the next check).

        Returns a dict::

            {
                'modules': {'evie_base': '19.0.1.0.0', ...},   # installed only
                'missing_modules': ['evie_crm', ...],
                'missing_models': ['evie.phase_stage_map', ...],
                'missing_fields': {'crm.lead': ['x_evie_phase', ...]},
                'database_uuid': '...',
                'ok': bool,
                # optional, when evie.activity_type_map exists:
                'activity_type_map_keys': ['Call', ...],
            }
        """
        if integration_service_id:
            self._store_integration_service_id(integration_service_id)
        module_names = ['evie_base'] + list(EXPECTED_MODELS)
        modules = self.env['ir.module.module'].sudo().search([
            ('name', 'in', module_names),
            ('state', '=', 'installed'),
        ])
        installed = {m.name: m.latest_version for m in modules}

        missing_modules = [name for name in EXPECTED_MODELS if name not in installed]

        missing_models = []
        missing_fields = {}
        for module_name in EXPECTED_MODELS:
            if module_name not in installed:
                continue
            for model_name in EXPECTED_MODELS.get(module_name, []):
                if model_name not in self.env:
                    missing_models.append(model_name)
            for model_name, field_names in EXPECTED_FIELDS.get(module_name, {}).items():
                if model_name not in self.env:
                    continue
                model_fields = self.env[model_name]._fields
                absent = [f for f in field_names if f not in model_fields]
                if absent:
                    missing_fields.setdefault(model_name, []).extend(absent)

        missing_automations = {}
        for module_name, automation_ids in EXPECTED_AUTOMATIONS.items():
            if module_name not in installed:
                continue
            absent = [
                automation_id for automation_id in automation_ids
                if self.env.ref(
                    f'{module_name}.{automation_id}',
                    raise_if_not_found=False,
                ) is None
            ]
            if absent:
                missing_automations[module_name] = absent

        ok = (
            not missing_modules and not missing_models and not missing_fields
            and not missing_automations
        )
        status = {
            'modules': installed,
            'missing_modules': missing_modules,
            'missing_models': missing_models,
            'missing_fields': missing_fields,
            'missing_automations': missing_automations,
            'database_uuid': self.env['ir.config_parameter'].sudo()
                .get_param('database.uuid'),
            'ok': ok,
        }
        # Vocabulary coverage (add-odoo-module-distribution): report the
        # tenant's activity-type mapping keys so Evie can detect drift
        # against the pinned CRM_ACTIVITY_TYPE definition. Optional section:
        # only present when the model exists (older evie_crm keeps passing).
        if 'evie.activity_type_map' in self.env:
            status['activity_type_map_keys'] = sorted(set(
                self.env['evie.activity_type_map'].sudo().search([])
                .mapped('evie_activity_type')
            ))
        _logger.info("Evie health status: %s", status)
        return status

    @api.model
    def get_model_ids(self, model_names):
        """Resolve ``ir.model`` ids for the given model names (sudo).

        Odoo 19 restricts ``ir.model`` read access to administrator-level
        groups, so the integration's least-privilege API user cannot
        resolve ``mail.activity.res_model_id`` anchors through the ORM
        (odoo-server-side-model-resolution). This method performs the
        lookup server-side instead — mirroring how ``get_status`` exposes
        the module registry.

        Only the requested names are returned, never the full registry.
        Unknown model names map to ``None`` so the caller can distinguish
        "unknown model" from a transport error.

        Returns a dict::

            {'crm.lead': 623, 'does.not.exist': None}
        """
        names = [n for n in (model_names or []) if isinstance(n, str) and n]
        if not names:
            return {}
        records = self.env['ir.model'].sudo().search([('model', 'in', names)])
        found = {m.model: m.id for m in records}
        return {name: found.get(name) for name in names}

    @api.model
    def _store_integration_service_id(self, integration_service_id):
        """Persist the Evie integration service id (idempotent)."""
        param = self.env['ir.config_parameter'].sudo()
        key = 'evie.integration_service_id'
        value = str(int(integration_service_id))
        if param.get_param(key) != value:
            param.set_param(key, value)
            _logger.info("Evie integration service id provisioned: %s", value)

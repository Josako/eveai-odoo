"""Shared constants for all evie_* modules.

Single source of truth for the stable Evie funnel phase keys. These keys are
owned by the Evie platform (master data); they must match the keys of the
CRM_LEAD_PHASE dynamic list on the Evie side. Labels may be renamed per tenant
in Evie; these keys never change.
"""

#: Stable Evie CRM funnel phases (Evie is master). Order matters.
EVIE_PHASES = [
    "Suspect",
    "Prospect",
    "Cold Lead",
    "Warm Lead",
    "MQL",
    "SQL",
    "Sales Accepted",
    "Opportunity",
    "Converted",
    "Disqualified",
]

#: Odoo crm.lead type per phase default (see evie_crm seed data).
EVIE_PHASE_SELECTION = [(phase, phase) for phase in EVIE_PHASES]

#: Stable Evie language codes (ISO 639-1, Evie is master). Must match the
#: supported-language list on the Evie side (config.py). Used by
#: evie.language_map (in this module since 19.0.1.20.0 — shared by the
#: lead sync and the user preferences sync) to bind each code to one
#: res.lang.
EVIE_LANGUAGES = [
    ("en", "English"),
    ("fr", "French"),
    ("de", "German"),
    ("es", "Spanish"),
    ("it", "Italian"),
    ("pt", "Portuguese"),
    ("nl", "Dutch"),
    ("ru", "Russian"),
    ("zh", "Chinese"),
    ("ja", "Japanese"),
    ("ko", "Korean"),
]

EVIE_LANGUAGE_SELECTION = list(EVIE_LANGUAGES)

#: Stable Evie marketing initiative type keys (Evie is master). Must match
#: the seeded keys of the MARKETING_INITIATIVE_TYPE dynamic list on the Evie
#: side. Labels may be renamed per tenant in Evie; these keys never change.
#: Tenant-added keys are a deferred platform capability (marketing change
#: design D3b) — until then this fixed set is complete.
MARKETING_INITIATIVE_TYPES = [
    "Trade Show",
    "Webinar",
    "Campaign",
    "Conference",
    "Roadshow",
    "Other",
]

MARKETING_INITIATIVE_TYPE_SELECTION = [
    (key, key) for key in MARKETING_INITIATIVE_TYPES
]

#: Stable Evie marketing channel type keys (Evie is master). Must match the
#: seeded keys of the MARKETING_CHANNEL_TYPE dynamic list on the Evie side.
#: QR channel types arrive with the anonymous-rendering change (they get
#: behaviour then); tenant-added keys are deferred (design D3b).
MARKETING_CHANNEL_TYPES = [
    "Email",
    "Social",
    "Advertising",
    "Specialist",
    "Rep Capture",
    "Business Card",
    "Import",
    "Other",
]

MARKETING_CHANNEL_TYPE_SELECTION = [
    (key, key) for key in MARKETING_CHANNEL_TYPES
]

#: Evie entity kinds the open-in-Evie dispatcher (``action_evie_open``)
#: resolves, mapped to the request field the Evie view-token endpoint
#: expects for that kind. Moved from evie_crm's crm.lead into evie_base
#: (odoo-capture-card-view, design D3) so every model exposing the
#: dispatcher — native extensions like crm.lead and every capsule-link
#: mirror model alike — shares one registry; adding a future reference
#: type stays a registry entry, never new button plumbing or per-model
#: dispatcher overrides.
EVIE_OPEN_KINDS = {
    'document': 'document_version_id',
    'capsule': 'capsule_id',
    'chat_session': 'chat_session_id',
    'capture_media': 'document_version_id',
    # Capture list popup (capture-list-view): the reference is the scope
    # capsule id (marketing initiative or channel mirror).
    'capture_list': 'capsule_id',
    # Document picker popup (odoo-capsule-document-linking): the reference
    # is the capsule the picked document gets linked to.
    'document_picker': 'capsule_id',
    # CRM Fact review popup: the driving lead capsule is supplied separately.
    'change_set': 'change_set_id',
}

{
    'name': 'Evie Base',
    'version': '19.0.1.60.0',
    'category': 'Technical',
    'summary': 'Base layer for the Ask Eve AI (Evie) integration: conventions, settings and health surface',
    'description': """
Evie Base
=========

Foundation module for all Evie (Ask Eve AI) Odoo modules.

* Evie copilot removed (19.0.1.60.0, odoo-copilot-extension): no Odoo form
  uses the side panel any more (lead, contact and marketing initiative moved
  to the Evie Copilot browser extension), so the panel component, its
  template and styles are gone. So are the widgets only the lead's panel
  used: linked URLs (the ``evie.capsule.urls`` server methods stay — the
  extension calls them from the Odoo page), sent documents
  (``evie_sent_documents`` + ``evie.sent.documents``), the lead's personal
  links (``evie_personal_link``; ``evie.personal.link`` keeps the outreach
  destination choices) and the engagement pill helper. The widgets other
  forms still use stay.

* Evie copilot (19.0.1.59.0, odoo-evie-copilot): ``div.o_evie_copilot``
  after a form's sheet becomes a side panel holding everything Evie for the
  record — docked next to the sheet on wide screens (collapsible, remembered
  per browser), a drawer from the right edge on narrower ones, an inline
  section in dialogs. Its content is ordinary form arch, so fields keep
  loading and saving as before. Replaces the Evie notebook tabs.

* Partner LinkedIn health contract (19.0.1.58.0): expect
  ``res.partner.x_evie_linkedin_url`` from ``evie_crm`` so the partner Evie
  tab LinkedIn mirror cannot ship without the health surface noticing.

* Partner inbound health contract (19.0.1.57.0): the health surface also
  reports missing partner create/write automation rules required for
  historical and webhook-driven bidirectional reconciliation.

* Partner anchor health contract (19.0.1.56.0,
  contact-organisation-sync-problem): the health surface reports the
  ``res.partner`` capsule identity and last-synced fields supplied by
  ``evie_crm`` for outbound contact and organisation sync.

* Lead sent-document history (19.0.1.55.0, lead-outreach-history): the
  read-only ``evie_sent_documents`` view widget and ``evie.sent.documents``
  proxy present successful email sends and deduplicated tracked views with
  collapsed source-activity context; no links or relations are mutated.
  Versions 19.0.1.55.1–55.2 share outreach card chrome and engagement
  pills with personal links (``evie_engagement`` + ``o_evie_count_pill``).
  Version 19.0.1.55.3 labels tracked engagement as clicks (same wording as
  personal links), not views.

* Namespace conventions: modules ``evie_*``, models ``evie.*``, fields ``x_evie_*``
* Minimal Email activity preview/send dialog (19.0.1.53.0): the shared
  ``evie_actions`` primitive opens template choice, exact preview, explicit
  plain-website consent and sent/failure presentation through the generic
  action-execute channel with asserted acting identity. Versions 19.0.1.53.1
  and 19.0.1.53.2 fix dialog rendering by using a literal translated string
  expression instead of calling an unavailable JavaScript ``_t`` from the OWL
  template context. Version 19.0.1.53.3 forwards preview/send arguments and
  template-choice responses through the generic Odoo action executor
* Evie Email signatures (19.0.1.54.0): self-service HTML and plain-text
  signatures on My Preferences → Evie, mirrored bidirectionally through
  ``USER_CUSTOMISATION`` and kept separate from the native Odoo signature.
  Versions 19.0.1.54.1 and 19.0.1.54.2 keep both fields editable and give
  their HTML/plain-text editors bounded, visible click targets. Version
  19.0.1.54.3 places labels above full-width editors so Odoo 19's Preferences
  grid cannot collapse their input areas in the modal.   Version 19.0.1.54.4
  normalises Odoo-mangled ``http://{{ website }}`` hrefs on save.
  Versions 19.0.1.54.5–54.9 covered Insert-link experiments and
  HTML↔text pairing; 19.0.1.54.10 drops Odoo-side text pairing
  (fields stay independent; Evie admin still pairs) and keeps
  ``http://{{ website }}`` href normalisation on save
* Evie settings (webhook URL + TenantProject API key) under Settings
* Health/diagnostic surface (``evie.health``) so the Evie platform can verify
  installed module versions and required fields remotely; also reports the
  tenant's ``evie.activity_type_map`` keys (when the model exists) so Evie
  can detect vocabulary drift (add-odoo-module-distribution)
* A full-duplex "Test connection" action in the Evie settings: pings Evie
  with the configured credentials and reports both directions (Odoo → Evie
  and the live reverse check Evie → Odoo) with actionable error detail
* Shared phase vocabulary (stable Evie funnel phase keys)
* Evie menu root (Evie ▸ Configuration)
* Evie brand assets and web extensions shared by all verticals: the
  ``o_evie_icon`` CSS icon class, the ``evie_link`` field widget, the
  notebook tab branding (pure CSS on the core ``[name]`` tab hook) and
  the ``evie_brand_header`` view widget (odoo-evie-form-branding) for
  forms without a core notebook, where Odoo hides a single tab
* An Evie-styled form sheet on every form view (1.49.0, md and up, not in
  dialogs): rounded card with a soft shadow; every input, select and
  textarea of the sheet is the same soft rounded box (lilac hover, purple
  focus ring, purple border on required fields; titles and editable lists
  keep Odoo's style), read-only values padded to the same text start,
  purple section headings and active notebook tabs
* The Evie kanban design values (1.50.0) live in one shared stylesheet,
  ``static/src/css/evie_kanban.css`` (``--evie-kanban-*``), read by the
  Odoo Evie kanban views and by the admin client's capsule kanban boards
* The generic ``evie_actions`` field widget (odoo-capsule-actions): renders
  the data capsule actions discovered live from Evie for the record's
  capsule type as a compact Actions dropdown (matching the Evie admin
  client), with specialist selection and running-state feedback — no
  hardcoded action definitions in Odoo. Versions 19.0.1.54.11–54.15 wait
  until the synced terminal action status lands on the record, then reload
  the form once (no timed guess refreshes), with a waiting line under the
  menu while the result is in flight. From 19.0.1.54.15 a shared
  ``evie_refresh`` bus invalidates any open matching form/widget when
  Evie has a real result (actions, documents, transcripts, …)
  The running state follows the discovery payload's per-action busy
  metadata (busy_statuses matched against the bound status field), with
  a fallback for older payloads (sync-activity-proposal-to-odoo). From
  1.30.0 / 1.41.0 actions that declare ``ui_group`` / ``ui_group_label`` /
  ``ui_group_order`` in YAML render under labeled sections on every
  Evie-actions surface (CRM forms, marketing mirrors, meeting window, …)
  — live discovery via ``resModel``/``resId``, with type-catalog fallback
  before a capsule exists; failed discovery is never cached
* Reusable record-bound Evie components (1.19.0): ``EvieCapsuleActions``
  (the component behind ``evie_actions``; given ``resModel``/``resId`` it
  discovers the actions applicable to that record's capsule with their live
  running state, so any OWL component can embed them) and
  ``EvieCapsuleDocuments`` (the documents linked to the record's capsule,
  opened in the Evie document view; also the ``evie_capsule_documents``
  form view widget), backed by ``evie.actions.get_record_actions`` and
  ``evie.capsule.documents``
* ``EvieCapsuleUrls`` (odoo-lead-linked-urls, 1.46.0): the counterpart
  for external web references — the URL capsules linked to the record's
  capsule (CRM_ENTITY_HAS_URL) rendered as external links opening in a new
  tab, via ``evie.capsule.urls`` and the ``evie_capsule_urls`` form view
  widget. From 1.48.0 users who may write the record link a URL (dialog:
  URL, label, kind) and unlink URLs, with the same Link / Unlink buttons
  as the linked documents
* The ``evie.capsule.link`` abstract mixin (odoo-marketing-adapter):
  reusable link state for mirror models (``capsule_id``,
  ``capsule_version``, ``capsule_url``, ``sync_state``,
  ``last_sync_date``, ``local_dirty``) plus the shared Odoo → Evie event
  plumbing (sync-created guard with a per-model local-create opt-in via
  ``_evie_local_create`` — 1.16.0, odoo-marketing-mirror-create —
  ``/mirror-upsert`` notification, local_dirty retry queue, the generic
  ``action_evie_open`` view-token dispatcher behind the ``evie_link``
  widget)
* The shared ``EVIE_OPEN_KINDS`` registry (odoo-capture-card-view, 1.14.0):
  all open-in-Evie entity kinds (``capsule``, ``document``,
  ``chat_session``, ``capture_media``) live in ``evie_base.consts`` and the
  mixin dispatcher resolves from it, so every model exposing the
  dispatcher — native extensions and mirror models alike — supports the
  same kinds without per-model overrides; adding a kind stays a registry
  entry
* Shared marketing vocabulary (odoo-marketing-adapter): the stable
  MARKETING_INITIATIVE_TYPE / MARKETING_CHANNEL_TYPE key selections,
  mirroring the Evie dynamic lists (like EVIE_PHASES for the funnel)
* The shared tenant language map ``evie.language_map`` (relocated from
  ``evie_crm`` at 19.0.1.20.0, odoo-user-preferences-sync): one mapping
  for every consumer — the lead language sync and the user preferences
  sync — with existing entries adopted on upgrade
* Evie user preferences (odoo-user-preferences-sync): an Evie tab on the
  user's own Preferences form (My Preferences) editing the synced
  ``x_evie_booking_page_url``, with the native language field doubling as
  the Evie preferred language; preference writes are pushed to Evie via
  the ``/user-preferences`` webhook (echo-guarded), and Evie's outbound
  writes land here through the JSON-2 API

* Dynamic personal outreach widgets (landing-page-improvement): the lead
  preference stores the encoded value supplied by Evie, while personal links
  and their click counts load automatically on form open and window focus

This module contains no business logic itself; vertical modules
(``evie_crm``, ...) build on it.
""",
    'author': 'Ask Eve AI',
    'website': 'https://askeveai.be',
    'license': 'LGPL-3',
    'depends': ['base', 'base_setup', 'bus', 'web'],
    'data': [
        'security/ir.model.access.csv',
        'data/evie_language_map_data.xml',
        'views/evie_menus.xml',
        'views/res_config_settings_views.xml',
        'views/evie_language_map_views.xml',
        'views/res_users_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'evie_base/static/src/css/evie_kanban.css',
            'evie_base/static/src/scss/evie_brand.scss',
            'evie_base/static/src/js/evie_refresh_service.js',
            'evie_base/static/src/js/evie_action_progress_service.js',
            'evie_base/static/src/js/evie_form_refresh.js',
            'evie_base/static/src/js/evie_link_field.js',
            'evie_base/static/src/xml/evie_link_field.xml',
            'evie_base/static/src/js/evie_capsule_actions.js',
            'evie_base/static/src/xml/evie_capsule_actions.xml',
            'evie_base/static/src/js/evie_email_delivery_dialog.js',
            'evie_base/static/src/xml/evie_email_delivery_dialog.xml',
            'evie_base/static/src/js/evie_actions_field.js',
            'evie_base/static/src/xml/evie_actions_field.xml',
            'evie_base/static/src/js/evie_capsule_documents.js',
            'evie_base/static/src/xml/evie_capsule_documents.xml',
            'evie_base/static/src/js/evie_brand_header.js',
            'evie_base/static/src/xml/evie_brand_header.xml',
            'evie_base/static/src/js/evie_outreach_destination_field.js',
            'evie_base/static/src/xml/evie_outreach_destination_field.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}

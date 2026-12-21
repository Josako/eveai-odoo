{
    'name': 'Evie CRM',
    'version': '19.0.1.52.0',
    'category': 'Sales/CRM',
    'summary': 'Evie (Ask Eve AI) CRM integration: phase mapping, anchor fields and automation',
    'description': """
Evie CRM
========

Everything Evie adds to Odoo CRM:

* Lead and contact copilot move to the browser extension (19.0.1.52.0,
  odoo-copilot-extension): the lead and contact forms no longer have the
  Evie side panel; the Evie Copilot browser extension shows the record's
  Evie phase, actions, LinkedIn address, linked leads, related Evie records,
  consent and sync next to Odoo instead (its "Add lead" still runs
  action_evie_add_lead). The x_evie_* fields stay and keep syncing.

* Evie copilot (19.0.1.51.0, odoo-evie-copilot): the lead and contact
  Evie tabs move into the Evie side panel next to the sheet — actions,
  personal links, qualification, documents, consent and the open-in-Evie
  links, in the same order.

* CRM Fact review (19.0.1.50.0): outcome-specific consolidation chatter,
  durable review links and a tokenised Evie popup for every Odoo user with
  write access to the lead. Read-only action identity and ChangeSet metadata
  prevent unrelated actions from republishing earlier review work.

* Partner Evie tab and Contacts/Customers browse (19.0.1.49.0): Company /
  Person on the shared list and kanban cards, and an Evie notebook page
  with LinkedIn URL, linked leads/opportunities via ``partner_id`` (new
  leads can be created straight from the table), Evie Capsule ID
  (open-in-Evie) and last-synced. LinkedIn is watched by the
  partner upsert automation (CRM_CONTACT / CRM_ORGANISATION mapping).

* Bidirectional partner reconciliation (19.0.1.48.0): person/company create,
  mirrored-write and archive/unarchive automations send upsert hints through
  the shared authenticated webhook helper. Echo-guarded anchor writes stay
  silent and notification failures schedule follow-up without rollback.

* Contact and organisation partner anchors (19.0.1.47.0,
  contact-organisation-sync-problem): unique ``x_evie_capsule_id`` and
  read-only ``x_evie_last_synced`` on ``res.partner`` enable duplicate-safe
  outbound contact and organisation sync with adopt-before-create.

* Lead outreach history (19.0.1.46.0, lead-outreach-history): a read-only
  Sent documents section on the lead's Evie tab shows successful sends and
  tracked views after activities are completed. Reusable personal links are
  copied only from the lead; the activity retains its destination override
  and exact tracking without a duplicate copy list.

* Interaction note HTML (19.0.1.45.0): post/update interaction chatter notes
  with ``Markup`` so Odoo 19 keeps rendered HTML instead of escaping tags
  into visible ``&lt;p&gt;`` text on the lead.

* Evie Pipeline Sort-by (19.0.1.44.0): Sort-by menu on the Evie Lead Pipeline
  kanban, modes discovered from ``EVIE_PIPELINE_SORT_MODE_SPECS`` via
  ``crm.lead.evie_pipeline_sort_modes()`` (field-presence gated, same idea as
  Evie admin filter_fields); default order is highest score.

* Interaction chatter notes (19.0.1.42.0): unique ``x_evie_capsule_id`` on
  ``mail.message`` for idempotent, Evie-owned internal interaction notes.

* ``x_evie_`` fields on ``crm.lead`` (capsule link, Evie phase anchor, last sync)
  with chatter tracking, rendered as branded "open in Evie" links via the
  shared ``evie_link`` widget and brand assets from ``evie_base``
* ``evie.phase_stage_map``: tenant-maintained translation between the stable
  Evie funnel phases and this database's CRM stages, with seeded defaults
  (sales-accepted-phase-funnel-mapping: several stages may map to one phase —
  the default entry drives the forward direction; Sales Accepted added between
  SQL and Opportunity; corrected default stages SQL → New, Sales Accepted →
  Qualified, Opportunity → Proposition, Converted → Won for fresh installs)
* Automation rules keeping the anchor consistent and notifying Evie on
  stage changes and mapping changes
* Inbound sync (add-inbound-odoo-sync): automations notify Evie of lead
  creation, mirrored-field writes and archive/unarchive; ``x_evie_phase``
  is directly editable (Selection of the mapped phases); lead merges are
  reported to Evie (survivor + merged ids)

* Mirrored standard fields (complete-lead-sync-fields): job position
  (``function``) and company name (``partner_name``) are watched by the
  upsert automation so edits on either side stay in sync (mapping
  CRM_LEAD_ODOO_CRM 1.4.0). NB: ``mobile``/``title`` were removed from
  Odoo in 19.0 and are deliberately not mirrored

* Assignee & team sync (add-user-assignment-sync, mapping CRM_LEAD_ODOO_CRM
  1.5.0): the upsert automation also watches ``user_id`` and ``team_id``,
  so Odoo-side (re)assignment of the salesperson (manual or via Odoo's own
  assignment rules) flows into Evie as the ``CRM_ASSIGNED_TO_USER``
  relation, and the sales team lands read-only on the capsule. Evie-side
  assignments resolve via the identity-assertion bridge; unresolvable
  assignees produce a chatter warning posted from Evie

* Capsule actions (odoo-capsule-actions): the ``evie_actions`` widget from
  ``evie_base`` on the lead form (capsule type ``CRM_LEAD``), the action
  lifecycle fields ``x_evie_action_status``/``x_evie_action_message``, and a
  chatter notification when an action finishes or fails

* Evie Lead Pipeline (odoo-lead-pipeline-board): kanban, graph and pivot
  views over Evie-linked leads, grouped by the stable Evie phase — drag &
  drop phase changes via the existing phase-edit channel, a colour-coded
  qualification score on the cards, and drill-down reporting (count and
  average score per phase)

* Tags (add-tag-sync, mapping CRM_LEAD_ODOO_CRM 1.7.0): the upsert
  automation also watches ``tag_ids``, so rep tagging on a lead flows into
  Evie as ``TAGGED_WITH`` relations (and Evie-side tagging lands on the
  lead via the native field), and the Evie Lead Pipeline cards show the
  tags as coloured chips via the native many2many-tags widget. The tag
  dictionary itself stays anchorless — no ``x_evie_`` fields on
  ``crm.tag``; identity lives Evie-side

* Activities (add-crm-activity-sync): ``x_evie_`` anchors on
  ``mail.activity`` (capsule link + stable Evie activity-type key),
  ``evie.activity_type_map`` translating Evie type keys to this database's
  activity types (seeded defaults, tenant-editable), Evie-native activity
  types (LinkedIn outreach, Meeting Request) as module data, and automation
  rules notifying
  Evie of activity create/write/done and cancel (unlink). The map model
  exposes ``has_mapping`` next to ``odoo_type_for_key`` so Evie can detect
  the To-Do fallback and warn instead of staying silent
  (add-odoo-module-distribution)

* Activity outcomes (add-activity-sequences): ``x_evie_outcome`` selection
  on ``mail.activity`` backed by the ``evie.activity_outcome`` module data
  (stable keys: accepted / not_accepted / no_answer), editable on the
  activity form before marking done and synced to Evie with the
  completion, where it drives sequence branching

* Activity proposals (sync-activity-proposal-to-odoo): the specialist's
  proposal (``x_evie_proposed_content``, read-only) and the rep's final
  text (``x_evie_final_content``, editable and mirrored back to Evie) on
  ``mail.activity`` as two separate fields, the action feedback fields
  ``x_evie_action_status``/``x_evie_action_message`` (mirroring the lead),
  and the ``evie_actions`` widget bound on the activity popup (capsule
  type ``CRM_ACTIVITY``) so Evie actions like *Generate Proposal* and
  *Approve Proposal* run straight from the activity (mapping
  CRM_ACTIVITY_ODOO_CRM 1.2.0)

* Meeting preparation (19.0.1.41.0, add-meeting-preparation-specialist):
  read-only ``x_evie_preparation_content`` on ``mail.activity``, derived from
  the ordered meeting objectives and synced outbound only (mapping
  CRM_ACTIVITY_ODOO_CRM 1.12.0). It never joins the inbound upsert watchlist.

* Odoo email delivery key (19.0.1.40.0, add-activity-email-delivery):
  unique ``x_evie_delivery_key`` on ``mail.mail`` for adopt/reconcile after
  uncertain provider outcomes, plus health metadata and least-privilege
  read/create/write (never unlink) access for the integration salesperson.

* Email proposal subjects (19.0.1.39.0, add-activity-email-delivery):
  ``x_evie_proposed_subject`` (read-only, outbound-only) and
  ``x_evie_final_subject`` (editable and mirrored inbound) on
  ``mail.activity``. Both are plain text, independent of ``summary`` and
  visible only for Email activities. Only the final subject joins the
  upsert watchlist (mapping CRM_ACTIVITY_ODOO_CRM 1.11.0).

* Activity action completed hook (19.0.1.26.0): the automation
  ``[AUTO] Evie: activity action completed`` fires on writes of
  ``x_evie_action_status`` into DONE/FAILED, mirroring the lead; the
  Evie notification center (when installed) rings the bell for the
  assignee

* Lead-level outreach link target (19.0.1.27.0,
  lead-level-outreach-link-target): ``x_evie_outreach_link_target`` on
  ``crm.lead`` — the rep's per-lead choice of where the lead-only
  personal link lands (website with chat widget, or the standalone chat
  client; empty follows the tenant make default). Editable in the
  Personal link group of the lead form, watched by the lead upsert
  automation, and synced inbound-only to Evie (mapping
  CRM_LEAD_ODOO_CRM 1.12.0)

* Dynamic personal outreach destinations (landing-page-improvement):
  named landing pages and direct chat with independent click counts,
  loaded automatically and rendered across the full lead/activity width

* Linked URLs (odoo-lead-linked-urls, requires evie_base 19.0.1.46.0):
  a read-only "Linked URLs" group on the lead's Evie tab listing the URL
  capsules linked to the lead's capsule (CRM_ENTITY_HAS_URL) — label, kind
  and source, each row opening the external reference in a new tab; the
  listing is fetched live from Evie and refreshes on window focus, like
  the linked documents above it

* Evie form branding (odoo-evie-form-branding): the activity popup shows
  the same recognisable Evie section as the lead's Evie tab —
  ``evie_brand_header`` (icon + title) on top, then Actions /
  Synchronisation / Evie Context, including the new ``x_evie_last_synced``
  anchor on ``mail.activity`` (mapping CRM_ACTIVITY_ODOO_CRM 1.3.0)

* Shared open-in-Evie registry (odoo-capture-card-view): the
  ``EVIE_OPEN_KINDS`` kind registry moved into ``evie_base.consts`` —
  ``crm.lead`` inherits the shared set (``document``, ``capsule``,
  ``chat_session``, ``capture_media``) instead of keeping its own, so
  mirror models resolve the same kinds without per-model overrides

Evie is master over the funnel phase; this module translates to and from
this tenant's stages on stable IDs — never on display names.

Note (19.0.1.28.0, odoo-user-preferences-sync): the shared tenant language
map ``evie.language_map`` relocated to ``evie_base`` — existing entries
are adopted on upgrade; the lead language sync keeps resolving through the
same map.
""",
    'author': 'Ask Eve AI',
    'website': 'https://askeveai.be',
    'license': 'LGPL-3',
    'depends': ['evie_base', 'crm', 'base_automation'],
    'data': [
        'security/ir.model.access.csv',
        'data/evie_phase_stage_map_data.xml',
        'data/evie_activity_types.xml',
        'data/evie_activity_type_map_data.xml',
        'data/evie_activity_outcome_data.xml',
        'data/evie_automations.xml',
        'data/evie_partner_automations.xml',
        'views/evie_phase_stage_map_views.xml',
        'views/evie_activity_type_map_views.xml',
        'views/mail_activity_views.xml',
        'views/crm_lead_views.xml',
        'views/evie_lead_pipeline_views.xml',
        'views/res_partner_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'evie_crm/static/src/js/evie_crm_fact_review.js',
            'evie_crm/static/src/js/evie_pipeline_kanban.js',
            'evie_crm/static/src/xml/evie_pipeline_kanban.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}

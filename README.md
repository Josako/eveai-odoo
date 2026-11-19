# Evie Odoo Modules

Custom Odoo modules that connect an Odoo database to the Evie platform
(Ask Eve AI). **Tier 1 only:** these modules require Odoo.sh or self-hosted
Odoo (reference: Odoo 19 LTS). Odoo Online (SaaS) does not support custom
modules and is not supported.

The modules are a client of the Evie platform: without a running Evie
instance and a TenantProject API key they do nothing.

## Modules

| Module | Purpose |
|--------|---------|
| `evie_base` | Namespace conventions, Evie settings (webhook URL + API key), health surface (`evie.health.get_status`), shared webhook client, Evie menu root, shared brand assets (`o_evie_icon`, `evie_link` widget, notebook tab branding), generic `evie_actions` widget (dynamic capsule actions) |
| `evie_crm` | `x_evie_*` anchor fields on `crm.lead` (chatter-tracked, rendered as branded open-in-Evie links), `evie.phase_stage_map` (tenant phase ↔ stage mapping, seeded), `[AUTO] Evie` automation rules, Evie actions on the lead form |
| `evie_website` | Website Builder **Evie Chat** block (Strapi-style): drag onto a page, set magic link / chat client URL / chat API key in Customize. Complements the Embed Code / paste-snippet path (still supported, including on Odoo Online). Loads `EvieChat.init` on the published page. Depends on `website` + `evie_base` |
| `evie_notifications` *(not yet in the release set)* | Evie notification center: bell in the Odoo top bar with live notifications about lead and activity changes and finished Evie actions (`evie.notification`). Install it on top of `evie_crm`. See `documentation/odoo-notification-center.md` |
| `evie_meeting_planning` | Mirror models for objective/meeting templates and runtime plans/objectives. Runtime objectives carry a bidirectional `position`; preparation-created plans support source `SUGGESTED`. Current contract: 19.0.1.2.0. |
| `evie_meetings` *(not yet in the release set)* | Meeting window for Meeting and Call activities, opened from the chatter: meeting details and preparation, participants, in-browser recording or audio upload with Evie transcription, and meeting notes, all stored in Evie on the activity's capsule. Install it on top of `evie_crm`. See `documentation/odoo-meeting-window.md` |

## Conventions

- Modules: `evie_*` — models: `evie.*` — fields: `x_evie_*`
- No Studio for production artefacts; everything declarative in the modules.
- Semver, kept in step with the Evie config/capsule versions they serve.
- Install/upgrade is idempotent; seed data uses `noupdate` so tenant edits
  survive upgrades.

## Install

### Odoo.sh

Add this repository as a submodule of your Odoo.sh-linked repository — the
platform auto-detects `evie_base` and `evie_crm` as addons folders:

```bash
git submodule add -b <branch> <this-repo-url> evie
git commit -am "Add Evie modules" && git push
```

### Self-hosted

Copy (or clone) this directory onto the Odoo addons path, e.g. as
`/mnt/extra-addons`, then restart Odoo.

### Both

1. Install `evie_crm` (pulls in `evie_base`) via Apps.
2. Settings → Evie (Ask Eve AI): set the webhook base URL
   (`https://<evie-host>/api/v1/integrations/odoo`) and the TenantProject
   API key.
3. Review Evie ▸ Configuration ▸ Phase Mapping (seeded with the default
   funnel mapping; adjust stages per tenant).
4. **Website chat (optional, two paths):**
   - **Paste snippet** (any Odoo, including Online): Embed Code or Code
     Injection with the Evie widget snippet — unchanged.
   - **Building block** (Odoo.sh / self-hosted): install `evie_website`, then
     Website → Edit → Blocks → **Evie** → drag **Evie Chat**. In Customize
     set Magic link, Chat client URL (`https://<evie-host>/chat-client`) and
     a **CHAT**-scoped API key. Add the website domain to Evie’s allowed
     domains. The live widget appears on the published page (editor shows a
     placeholder only).

Upgrades: pull the new code, then upgrade the module per database
(`odoo -d <db> -u evie_crm --stop-after-init`) — a plain restart does not
apply field/data/view changes. Seeded defaults are `noupdate` data: an
upgrade *adds* new default records (e.g. a new activity-type mapping) and
never overwrites tenant edits.

## Distribution & upgrades (tenants)

Releases are published on the public mirror with immutable tags:
`release/<version>` (umbrella) and `<module>/<version>` (per module).
`COMPATIBILITY.md` (this directory, mirrored) maps every release to the
platform contract it satisfies. Three channels (details and per-archetype
guides: `documentation/odoo-module-upgrades.md`):

- **A — mirror**: Odoo.sh tenants update the submodule to a release tag
  (the build applies the upgrade); self-hosted pull the clone and run
  `-u` per database.
- **B — platform bundle**: download the version-stated zip from the Evie
  integration settings, unpack onto the addons path, run `-u` per database.
- **C — push orchestration** (opt-in, Odoo.sh): the platform team (partner
  role) pushes the submodule-pointer bump with a tenant-granted write
  deploy key. Revocable by disabling the flag and/or removing the key.

## Integration identity (security best practice)

The Evie → Odoo sync authenticates with a **personal Odoo API key** — and an
API key is always bound to an internal user. Whose key the tenant uses is a
conscious choice with security, audit and licence consequences:

| Option | Licence cost | Consequence |
|--------|--------------|-------------|
| **A. Reuse an existing (admin) user's key** | none | Chatter entries for sync writes are attributed to that user; setting the user's avatar to the Evie logo also brands their *manual* actions — not recommended beyond a quick trial. |
| **B. Dedicated "Evie" internal user (recommended)** | Odoo **Enterprise**: one extra licensed user per tenant; Odoo **Community**: none | Clean audit identity, least privilege (grant only rights on the synced models), avatar can carry the Evie logo. This is the security best practice. |
| **C. "Evie" partner as note author** | none (partners are not users) | Only applies to notes Evie *posts* to the chatter; automatic field-tracking entries always take the API-key user as author. |

Recommendation: option B. Create a dedicated internal user (e.g. `evie-sync`),
restrict its rights to the synced models, generate its API key under
*My Preferences → Account Security*, and upload the Evie logo as its avatar.
Grant the required groups with the idempotent shell script
`scripts/grant_integration_user_groups.py` (Sales/User: All Documents plus,
per installed mirror module, that module's manager group — the sales groups
deliberately have no create-rights on the mirror models).

## Branding assets

`evie_base` ships the shared web assets (backend bundle): the `o_evie_icon`
CSS class (turns any `icon="o_evie_icon"` button attribute into the Evie
logo), the `evie_link` field widget and the notebook tab branding patch.
Master logos live in `brand/logos/`; module copies under `static/` are
derived from them (colour variant by default). When the master logos change,
refresh the derived copies.

## Capsule actions on the lead form (evie_crm ≥ 19.0.1.4.0)

The lead form (Evie tab, *Actions*) offers the data capsule actions Evie
has configured for `CRM_LEAD` (e.g. *Research lead*, *Rescore lead*) —
discovered **live** from Evie via `GET <base>/capsule-actions` and cached
server-side for 30 minutes, so adding an action in the Evie configuration
never requires a module upgrade here. Behaviour:

- An action with no active specialist in Evie renders **disabled** with the
  reason; with several specialists a selection dialog is offered.
- Clicking executes via `POST <base>/action-execute` (the current Odoo user
  is sent as audit info only, together with the provisioned integration
  service id). Errors surface as a dialog, acceptance as a notification.
- While an action runs, the synced `x_evie_action_status` (`RESEARCHING`)
  disables the buttons; on completion the `[AUTO] Evie: action completed`
  rule posts the outcome to the chatter.
- The `evie_actions` widget lives in `evie_base`; future verticals reuse it
  with their own `capsule_type` view option.

## Adding a new "open in Evie" reference type

The lead form renders Evie references via the `evie_link` widget, which calls
the single dispatcher `crm.lead.action_evie_open(kind, reference)`. To add a
reference type:

1. Add the kind to `EVIE_OPEN_KINDS` in `evie_base/consts.py`
   (maps the kind to the view-token request field; shared by `crm.lead`
   and every capsule-link mirror model).
2. Teach the Evie view-token endpoint the new kind (view-token request
   handling plus a view route that renders it) on the Evie platform side.
3. Render the field with `widget="evie_link"` and `options="{'kind': ...}"`.

Existing kinds: `document` (document version), `capsule` (Data Capsule),
`chat_session` (read-only chat session page — the conversation a lead
was captured in, sync-lead-chat-session) and `capture_media` (read-only
media page streaming the original capture image, odoo-capture-card-view).
The interactive `chat` popup kind
is issued by Evie only (capsule actions); it is not an `evie_link` kind.

## Contract with the Evie platform

- Evie → Odoo: push sync writes `type`/`stage_id` per the mapping and
  **always** writes `x_evie_phase`, `x_evie_capsule_id`, `x_evie_last_synced`.
  Evie writes with context `evie_skip_phase_event=True` to prevent echo loops.
- Odoo → Evie: `[AUTO] Evie: stage → phase` reverse-translates the stage via
  the mapping, updates `x_evie_phase` and POSTs the translated phase to
  `<base>/stage-change`. Mapping changes POST to `<base>/mapping-changed`.
- Health: `evie.health.get_status` (callable via the JSON-2 API) reports
  installed `evie_*` versions and missing fields/models. The call doubles as
  the integration identity handshake (integration-run-attention-audit): Evie
  passes its `integration_service_id`, which the module persists as the
  `evie.integration_service_id` config parameter and sends with every
  `action-execute`; the response carries `database_uuid`, which Evie stores
  as a read-only system field in the integration configuration (refreshed
  automatically, e.g. after a database restore). Evie validates the reported
  id against the authenticated tenant; attentions created by Odoo-initiated
  runs are audit-only records (immediately closed, carrying the Odoo user,
  integration and event id) because follow-up happens in Odoo itself.
- Actions: discovery via `GET <base>/capsule-actions?capsule_type=...`,
  execution via `POST <base>/action-execute` — both generic over the
  action kinds configured in Evie.

## Licence

LGPL-3 (see the module manifests).

"""res.users extension: Evie-synced user preferences
(odoo-user-preferences-sync).

Makes the user preferences Evie acts on editable from Odoo's own My
Preferences screen and keeps them in sync bi-directionally:

* the native ``lang`` field doubles as the Evie preferred language —
  translated through the tenant's shared ``evie.language_map`` before
  notifying Evie (an unmapped language is skipped, never cleared);
* ``x_evie_booking_page_url`` and the Evie Email signature fields mirror
  their USER_CUSTOMISATION options — Evie stays the validating authority.

Loop prevention (design D5): writes carrying the ``evie_sync_origin``
context flag (Evie's own outbound writes) never notify Evie back, and a
write whose effective values did not change never fires the webhook.
"""

import logging
import re
from urllib.parse import unquote

from odoo import fields, models

_logger = logging.getLogger(__name__)

_WEBSITE_PLACEHOLDER = "{{ website }}"
# Odoo’s link dialog prefixes http(s):// onto {{ website }}; also tolerate
# URL-encoding and missing spaces so Evie composition substitutes correctly.
_WEBSITE_HREF_ATTR = re.compile(
    r"""href\s*=\s*(['"])(?:https?://)?(?:\{\{\s*website\s*\}\}|%7B%7B(?:%20|\s)*website(?:%20|\s)*%7D%7D)\1""",
    re.IGNORECASE,
)
_WEBSITE_TOKEN = re.compile(r"\{\{\s*website\s*\}\}", re.IGNORECASE)

#: Context flag set by Evie's outbound preference writes so this hook does
#: not echo them back to Evie.
EVIE_SYNC_CONTEXT_KEY = 'evie_sync_origin'

#: Odoo fields to USER_CUSTOMISATION keys mirrored to Evie.
EVIE_CUSTOMISATION_FIELDS = {
    'x_evie_booking_page_url': 'booking_page_url',
    'x_evie_email_signature_html': 'evie_email_signature_html',
    'x_evie_email_signature_text': 'evie_email_signature_text',
}

#: res.users fields mirrored to the Evie user preferences.
EVIE_SYNCED_FIELDS = ('lang', *EVIE_CUSTOMISATION_FIELDS)


class ResUsers(models.Model):
    _inherit = 'res.users'

    x_evie_booking_page_url = fields.Char(
        string='Booking Page URL',
        copy=False,
        help="Public URL of your online booking page (e.g. Calendly). "
             "Synced with Evie, which offers it to visitors who request an "
             "appointment, in preference over the company booking page.",
    )
    x_evie_email_signature_html = fields.Html(
        string='Evie Email Signature',
        copy=False,
        help="Optional signature for Email activities sent through Evie. "
             "Use the editor Link tool with display text and {{ website }} "
             "as the URL; saves normalise Odoo's http://{{ website }} rewrite. "
             "Separate from the native Odoo signature.",
    )
    x_evie_email_signature_text = fields.Text(
        string='Evie Email Signature Plain Text',
        copy=False,
        help="Optional plain-text Evie email signature. Use {{ website }} "
             "for the tracked personal website link. Edited independently "
             "of the HTML field in Odoo (Evie admin can pair them).",
    )

    @property
    def SELF_READABLE_FIELDS(self):
        """Odoo 19 pattern: extend the property so a user may read their
        own booking page URL without administrator rights."""
        return super().SELF_READABLE_FIELDS + list(EVIE_CUSTOMISATION_FIELDS)

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + list(EVIE_CUSTOMISATION_FIELDS)

    @staticmethod
    def _normalize_evie_signature_html(value):
        """Canonicalise website-link hrefs mangled by the HTML link dialog."""
        if not value or not isinstance(value, str):
            return value

        def _rewrite_href(match):
            quote = match.group(1)
            return f"href={quote}{_WEBSITE_PLACEHOLDER}{quote}"

        normalised = _WEBSITE_HREF_ATTR.sub(_rewrite_href, unquote(value))
        return _WEBSITE_TOKEN.sub(_WEBSITE_PLACEHOLDER, normalised)

    def write(self, vals):
        vals = dict(vals)
        html_key = 'x_evie_email_signature_html'
        text_key = 'x_evie_email_signature_text'
        if html_key in vals and vals[html_key]:
            vals[html_key] = self._normalize_evie_signature_html(vals[html_key])
        if text_key in vals and vals[text_key] and isinstance(vals[text_key], str):
            vals[text_key] = _WEBSITE_TOKEN.sub(
                _WEBSITE_PLACEHOLDER, vals[text_key]
            )
        watched = {key for key in EVIE_SYNCED_FIELDS if key in vals}
        notify = bool(watched) and not self.env.context.get(EVIE_SYNC_CONTEXT_KEY)
        old_values = {}
        if notify:
            for user in self:
                old_values[user.id] = {key: user[key] or False for key in watched}
        result = super().write(vals)
        if notify:
            for user in self:
                changed = {
                    key for key in watched
                    if (user[key] or False) != old_values[user.id][key]
                }
                if changed:
                    user._evie_notify_preferences(changed)
        return result

    def _evie_notify_preferences(self, changed_fields):
        """Push the changed synced preferences to Evie (fire-and-forget).

        Failures never roll back the user's save: they are logged, and the
        next preference change converges Evie again.
        """
        payload = {
            'external_user': {
                'id': self.id,
                'name': self.name,
                'email': self.email or self.login,
            },
        }
        customisation_options = {
            option: self[field_name] or None
            for field_name, option in EVIE_CUSTOMISATION_FIELDS.items()
            if field_name in changed_fields
        }
        if customisation_options:
            # None clears the option Evie-side.
            payload['customisation_options'] = customisation_options
        if 'lang' in changed_fields:
            evie_code = self._evie_language_code()
            if evie_code:
                payload['preferred_language'] = evie_code
        if not any(key in payload
                   for key in ('preferred_language', 'customisation_options')):
            return
        ok, detail = self.env['evie.webhook'].post('/user-preferences', payload)
        if not ok and detail != 'not_configured':
            _logger.warning(
                "Evie user-preferences notification failed for user %s: %s",
                self.id, detail)

    def _evie_language_code(self):
        """Translate this user's Odoo language to the Evie ISO 639-1 code
        via the tenant's shared language map.

        Returns None when the language is unmapped — the sync then skips
        the language entirely (it never clears), consistent with the lead
        language sync.
        """
        if not self.lang:
            return None
        lang = self.env['res.lang'].sudo().search(
            [('code', '=', self.lang)], limit=1)
        if not lang:
            return None
        mapping = self.env['evie.language_map'].sudo().search(
            [('odoo_lang_id', '=', lang.id)], limit=1)
        return mapping.evie_language if mapping else None

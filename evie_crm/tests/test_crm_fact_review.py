"""Controller and asset contracts for CRM Fact ChangeSet review."""
from unittest.mock import MagicMock, patch

from odoo.exceptions import AccessError, UserError
from odoo.tests.common import TransactionCase

from odoo.addons.evie_crm.controllers.review import EvieCrmFactReviewController

MODULE = 'odoo.addons.evie_crm.controllers.review'


class TestCrmFactReviewController(TransactionCase):
    def setUp(self):
        super().setUp()
        self.controller = EvieCrmFactReviewController()
        self.lead = MagicMock()
        self.lead.id = 42
        self.lead.x_evie_capsule_id = 314
        self.request = MagicMock()
        self.request.env.user = self.env.user
        self.lead_model = self._lead_model()
        self.webhook = MagicMock()
        self.request.env.__getitem__.side_effect = lambda model: {
            'crm.lead': self.lead_model,
            'evie.webhook': self.webhook,
        }[model]

    def _lead_model(self):
        model = MagicMock()
        model.with_context.return_value.browse.return_value = self.lead
        return model

    def test_write_access_opens_exact_historical_change_set(self):
        self.request.redirect.side_effect = lambda url, local: (url, local)
        webhook = self.webhook
        webhook.post_for_json.return_value = (
            True, {'view_url': 'https://evie.example.com/review/token'})
        with patch(f'{MODULE}.request', self.request):
            result = self.controller.open_change_set(42, 'set-old')

        self.lead.check_access.assert_called_once_with('write')
        payload = webhook.post_for_json.call_args.args[1]
        assert payload['kind'] == 'change_set'
        assert payload['change_set_id'] == 'set-old'
        assert payload['capsule_id'] == 314
        assert payload['user']['id'] == self.env.user.id
        assert result == ('https://evie.example.com/review/token', False)

    def test_read_only_user_is_refused_before_token_exchange(self):
        self.lead.check_access.side_effect = AccessError('read only')
        webhook = self.webhook
        with patch(f'{MODULE}.request', self.request):
            with self.assertRaises(AccessError):
                self.controller.open_change_set(42, 'set-old')
        webhook.post_for_json.assert_not_called()

    def test_missing_lead_and_anchor_are_visible_errors(self):
        self.lead.exists.return_value = False
        with patch(f'{MODULE}.request', self.request):
            with self.assertRaises(UserError):
                self.controller.open_change_set(42, 'set-old')

        self.lead.exists.return_value = self.lead
        self.lead.x_evie_capsule_id = False
        with patch(f'{MODULE}.request', self.request):
            with self.assertRaises(UserError):
                self.controller.open_change_set(42, 'set-old')

    def test_evie_failure_does_not_redirect(self):
        self.webhook.post_for_json.return_value = (
            False, 'Evie unavailable')
        with patch(f'{MODULE}.request', self.request):
            with self.assertRaises(UserError):
                self.controller.open_change_set(42, 'set-old')
        self.request.redirect.assert_not_called()

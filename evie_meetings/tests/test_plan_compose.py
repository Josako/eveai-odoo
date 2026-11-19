"""Controller contract for additive multi-source plan composition."""

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock

from odoo.addons.evie_meetings.models.mail_activity import MailActivity
from odoo.exceptions import UserError


class FakeRecordset:
    def __init__(self, records):
        self.records = records

    def __iter__(self):
        return iter(self.records)

    def exists(self):
        return bool(self.records)

    def mapped(self, field):
        return [getattr(record, field) for record in self.records]


class FakeModel:
    def __init__(self, records):
        self.records = records

    def browse(self, ids):
        wanted = set(ids if isinstance(ids, list) else [ids])
        return FakeRecordset([record for record in self.records if record.id in wanted])


class FakeEnv:
    def __init__(self, models):
        self.models = models
        self.lang = 'en_US'

    def __getitem__(self, model_name):
        return self.models[model_name]


class TestPlanCompose(TestCase):

    def setUp(self):
        self.templates = [
            SimpleNamespace(id=1, capsule_id='101', exists=lambda: True),
            SimpleNamespace(id=2, capsule_id='102', exists=lambda: True),
        ]
        self.objectives = [
            SimpleNamespace(id=9, capsule_id='201', exists=lambda: True)]
        self.plan = SimpleNamespace(status='DRAFT')
        self.call = MagicMock()
        self.activity = SimpleNamespace(
            env=FakeEnv({
                'meeting.template': FakeModel(self.templates),
                'objective.template': FakeModel(self.objectives),
            }),
            res_model='crm.lead',
            res_id=55,
            _evie_meeting_activity=lambda _access: self.activity,
            _evie_meeting_plan_mirror=lambda: self.plan,
            _evie_meeting_capsule_id=lambda: '42',
            _evie_meeting_call=self.call,
        )

    def test_multi_source_payload_uses_ordered_lists(self):
        MailActivity.evie_meeting_compose_plan(self.activity, [1, 2], [9])

        payload = self.call.call_args.args[1]
        assert payload['template_capsule_ids'] == ['101', '102']
        assert payload['objective_capsule_ids'] == ['201']
        assert payload['activity_capsule_id'] == '42'

    def test_scalar_legacy_selection_is_accepted(self):
        MailActivity.evie_meeting_compose_plan(self.activity, 1)

        payload = self.call.call_args.args[1]
        assert payload['template_capsule_ids'] == ['101']
        assert payload['objective_capsule_ids'] == []

    def test_confirmed_plan_hides_replanning(self):
        self.plan.status = 'CONFIRMED'

        with self.assertRaises(UserError):
            MailActivity.evie_meeting_compose_plan(self.activity, 1)
        self.call.assert_not_called()

{
    'name': 'Evie Meetings',
    'version': '19.0.1.6.3',
    'category': 'Sales/CRM',
    'summary': 'Meeting window for Meeting and Call activities: details, recording and notes, stored in Evie',
    'description': """
Evie Meetings
=============

A meeting "cockpit" for Meeting and Call activities on Evie-linked leads,
opened from the activity in the lead's chatter (odoo-meeting-window).

* Meeting details: the activity, the calendar event (time, location, video
  link, attendees), the lead and the preparation (activity note and the
  Evie proposal)
* Recording: record the meeting in the browser or add an existing audio
  file; recordings are stored in Evie next to the Workspace client's
  meetings, linked to the activity's CRM_ACTIVITY capsule, and transcribed
  there (with speaker naming)
* Notes: taken during the meeting, kept as a draft in the browser and saved
  to Evie as the activity's meeting notes
* Recording keeps running while you navigate Odoo; a recording indicator in
  the top bar leads back to the window
* "Mark Done" (with optional feedback) right in the window
* The window stays reachable after the activity is done: the "done" message
  in the chatter links back to it (``/odoo/evie-meeting/<activity id>``)
* "Evie Meetings" smart button on the lead (19.0.1.5.0): all its Meeting
  and Call activities, planned and done, in a list with search, filters
  (meetings, calls, planned, done, mine) and grouping; a row opens the
  meeting window
* Evie actions and documents in the meeting window (19.0.1.5.0): the
  activity capsule's actions (process meeting, refine proposal, ...) with
  live running state in a panel right after the details, and a Documents
  panel with the documents linked to the capsule, via
  the reusable ``evie_base`` components (requires evie_base 19.0.1.19.0)
* With Evie Notifications installed, the assignee gets a bell notification
  when a recording's transcript is ready or its transcription failed;
  clicking it opens the meeting window. From 19.0.1.6.3 open views reload
  via the shared ``evie_refresh`` bus when the transcript (or any other
  Evie result) lands — no hard refresh
* Meeting plan (19.0.1.1.0, add-odoo-meeting-library-sync): the window
  shows the meeting's objectives in every phase — added from a library
  template or from scratch when scheduling (the Evie copy action, polled
  until the mirrors land), annotated with rep notes and ad-hoc objectives
  during preparation, and visible as the guideline during the live
  meeting. The plan surface reads the local ``evie_meeting_planning``
  mirrors; edits flow back to Evie via the mirror synchronisation

Audio never passes through the Odoo server: the browser uploads to and
streams from Evie with short-lived, single-activity links that Odoo requests
server-side with the API key.
""",
    'author': 'Ask Eve AI',
    'website': 'https://askeveai.be',
    'license': 'LGPL-3',
    'depends': ['evie_base', 'evie_crm', 'evie_meeting_planning', 'mail', 'calendar'],
    'data': [
        'data/mail_templates.xml',
        'views/crm_lead_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'evie_meetings/static/src/scss/evie_meetings.scss',
            'evie_meetings/static/src/js/meeting_recorder_service.js',
            'evie_meetings/static/src/js/meeting_recording_indicator.js',
            'evie_meetings/static/src/xml/meeting_recording_indicator.xml',
            'evie_meetings/static/src/js/meeting_window.js',
            'evie_meetings/static/src/xml/meeting_window.xml',
            'evie_meetings/static/src/js/activity_patch.js',
            'evie_meetings/static/src/xml/activity_patch.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}

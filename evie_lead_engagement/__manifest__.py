{
    'name': 'Evie Lead Engagement',
    'version': '19.0.1.1.0',
    'category': 'Sales/CRM',
    'summary': 'Local mirrors for Evie lead engagement plans and canonical customer knowledge',
    'description': """
Evie Lead Engagement
====================

Provides capsule-linked mirrors for LEAD_ENGAGEMENT_PLAN and
LEAD_KNOWLEDGE_ITEM. Evie owns consolidation, provenance and run history;
representatives edit intention, playbooks and knowledge through the normal
mirror write-back channel. The meeting library remains read-only for sales
users and consolidation runs never become editable Odoo business objects.
""",
    'author': 'Ask Eve AI',
    'website': 'https://askeveai.be',
    'license': 'LGPL-3',
    'depends': ['evie_meeting_planning'],
    'data': [
        'security/evie_engagement_groups.xml',
        'security/ir.model.access.csv',
        'data/evie_automations.xml',
        'data/evie_cron.xml',
        'views/lead_engagement_plan_views.xml',
        'views/lead_knowledge_item_views.xml',
        'views/evie_engagement_menus.xml',
        'views/crm_lead_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'evie_lead_engagement/static/src/scss/evie_lead_engagement.scss',
            'evie_lead_engagement/static/src/js/evie_engagement_overview.js',
            'evie_lead_engagement/static/src/xml/evie_engagement_overview.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}

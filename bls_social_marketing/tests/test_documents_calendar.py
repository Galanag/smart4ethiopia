import base64

from odoo.exceptions import ValidationError

from .common import SocialMarketingCommon


class TestDocumentsCalendarViews(SocialMarketingCommon):

    def test_documents_follow_campaign_and_post(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        post = self.create_post(campaign, self.facebook, self.account_training_fb, self.user_training)
        document = self.Document.create({
            'name': 'September brief',
            'post_id': post.id,
            'category': 'brief',
            'datas': base64.b64encode(b'campaign brief'),
            'filename': 'brief.txt',
            'user_id': self.user_training.id,
        })
        self.assertEqual(document.campaign_id, campaign)
        self.assertEqual(document.company_id, self.company_training)
        self.assertEqual(campaign.document_count, 1)
        self.assertEqual(post.document_count, 1)
        action = campaign.action_view_documents()
        self.assertEqual(action['res_model'], 'bls.marketing.document')
        self.assertEqual(action['domain'], [('campaign_id', '=', campaign.id)])
        self.assertFalse(campaign._external_document_action())
        self.assertFalse(campaign.has_external_documents)
        with self.assertRaises(ValidationError):
            self.Document.create({
                'name': 'Orphan',
                'company_id': self.company_training.id,
                'category': 'other',
            })

    def test_document_categories_cover_marketing_material(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        categories = ['material', 'image', 'video', 'brief', 'design', 'agreement']
        for category in categories:
            self.Document.create({
                'name': category,
                'campaign_id': campaign.id,
                'category': category,
            })
        self.assertEqual(campaign.document_count, len(categories))

    def test_marketing_calendar_separates_companies(self):
        training = self.create_campaign(self.company_training, self.user_training, name='Training September')
        technology = self.create_campaign(self.company_technology, self.user_technology, name='Technology September')
        properties = self.create_campaign(self.company_properties, self.admin_marketing, name='Properties September')
        account_properties = self.Account.create({
            'name': 'Smart Properties Instagram',
            'platform_id': self.instagram.id,
            'company_id': self.company_properties.id,
            'user_id': self.admin_marketing.id,
        })
        training_post = self.create_post(training, self.facebook, self.account_training_fb, self.user_training, name='Smart Training Facebook', planned_date='2026-09-25')
        technology_post = self.create_post(technology, self.linkedin, self.account_technology_li, self.user_technology, name='Smart Technologies LinkedIn', planned_date='2026-09-26')
        properties_post = self.create_post(properties, self.instagram, account_properties, self.admin_marketing, name='Smart Properties Instagram', planned_date='2026-09-28')
        planned = self.Post.search([
            ('planned_date', '>=', '2026-09-25'),
            ('planned_date', '<=', '2026-09-28'),
            ('state', 'not in', ('published', 'cancelled')),
        ])
        self.assertEqual(set(planned.ids), {training_post.id, technology_post.id, properties_post.id})
        self.assertEqual(str(training_post.planned_datetime.date()), '2026-09-25')
        self.assertEqual(str(technology_post.planned_datetime.date()), '2026-09-26')
        self.assertEqual(str(properties_post.planned_datetime.date()), '2026-09-28')

    def test_views_and_reporting_actions_load(self):
        self.Campaign.get_views([
            (False, 'form'), (False, 'list'), (False, 'kanban'), (False, 'search'),
            (False, 'pivot'), (False, 'graph'), (False, 'calendar'), (False, 'activity'),
        ])
        self.Post.get_views([
            (False, 'form'), (False, 'list'), (False, 'kanban'), (False, 'search'),
            (False, 'pivot'), (False, 'graph'), (False, 'calendar'),
        ])
        for model in ('bls.social.platform', 'bls.social.account', 'bls.social.content.type', 'bls.marketing.document'):
            self.env[model].get_views([(False, 'form'), (False, 'list'), (False, 'search')])
        lead_form = self.Lead.get_view(view_type='form')['arch']
        self.assertIn('marketing_campaign_id', lead_form)
        self.assertIn('social_post_id', lead_form)
        self.assertIn('source_id', lead_form)
        order_form = self.Order.get_view(view_type='form')['arch']
        self.assertIn('marketing_campaign_id', order_form)
        self.assertTrue(self.env.ref('bls_social_marketing.action_lead_revenue_analysis'))
        campaign_form = self.env.ref('bls_social_marketing.view_marketing_campaign_form').arch
        for action_name in ('action_view_posts', 'action_view_leads', 'action_view_opportunities', 'action_view_sales', 'action_view_documents'):
            self.assertIn(action_name, campaign_form)
        post_form = self.env.ref('bls_social_marketing.view_social_post_form').arch
        for action_name in ('action_submit', 'action_approve', 'action_schedule', 'action_mark_published', 'action_cancel'):
            self.assertIn(action_name, post_form)

from odoo.exceptions import UserError, ValidationError

from .common import SocialMarketingCommon


class TestCampaign(SocialMarketingCommon):

    def test_sequence_and_utm_link(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        other = self.create_campaign(self.company_technology, self.user_technology, name='Cloud Launch')
        self.assertTrue(campaign.reference.startswith('MC/'))
        self.assertNotEqual(campaign.reference, other.reference)
        self.assertTrue(campaign.utm_campaign_id)
        self.assertEqual(campaign.utm_campaign_id.title, campaign.name)
        campaign.write({'name': 'Website Development 2026'})
        self.assertEqual(campaign.utm_campaign_id.title, 'Website Development 2026')

    def test_status_flow_and_invalid_jump(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        campaign.action_plan()
        self.assertEqual(campaign.state, 'planned')
        campaign.action_start()
        self.assertEqual(campaign.state, 'running')
        campaign.action_complete()
        self.assertEqual(campaign.state, 'completed')
        with self.assertRaises(UserError):
            campaign.action_cancel()
        campaign.action_reset_draft()
        self.assertEqual(campaign.state, 'draft')
        campaign.action_start()
        self.assertEqual(campaign.state, 'running')

    def test_new_campaign_cannot_start_outside_draft(self):
        with self.assertRaises(UserError):
            self.Campaign.create({
                'name': 'Already running',
                'company_id': self.company_training.id,
                'user_id': self.user_training.id,
                'state': 'running',
            })

    def test_end_date_before_start_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_campaign(
                self.company_training,
                self.user_training,
                date_start='2026-10-10',
                date_end='2026-10-01',
            )

    def test_running_campaign_cannot_be_deleted(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        campaign.action_start()
        with self.assertRaises(UserError):
            campaign.unlink()

    def test_products_notes_and_company_currency(self):
        template = self.product.product_tmpl_id
        campaign = self.create_campaign(
            self.company_training,
            self.user_training,
            product_ids=[(6, 0, [template.id])],
            notes='Internal brief',
        )
        self.assertIn(template, campaign.product_ids)
        self.assertEqual(campaign.currency_id, self.company_training.currency_id)
        self.assertEqual(campaign.notes, 'Internal brief')

    def test_activities_meetings_and_notes(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        activity = campaign.activity_schedule(
            'mail.mail_activity_data_todo',
            date_deadline='2026-09-20',
            summary='Prepare brief',
            note='Collect offers',
            user_id=self.user_training.id,
        )
        self.assertEqual(activity.user_id, self.user_training)
        self.assertEqual(str(activity.date_deadline), '2026-09-20')
        start, stop = self.future()
        meeting = self.env['calendar.event'].create({
            'name': 'Campaign kickoff',
            'start': start,
            'stop': stop,
            'marketing_campaign_id': campaign.id,
        })
        self.assertIn(meeting, campaign.meeting_ids)
        campaign.message_post(body='Kickoff notes')
        self.assertTrue(campaign.message_ids)

    def test_campaign_stat_actions(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        self.create_post(campaign, self.facebook, self.account_training_fb, self.user_training)
        posts = campaign.action_view_posts()
        leads = campaign.action_view_leads()
        sales = campaign.action_view_sales()
        self.assertEqual(posts['res_model'], 'bls.social.post')
        self.assertEqual(posts['domain'], [('campaign_id', '=', campaign.id)])
        self.assertEqual(leads['domain'][1], ('type', '=', 'lead'))
        self.assertIn(('state', '=', 'sale'), sales['domain'])
        self.assertEqual(campaign.post_count, 1)

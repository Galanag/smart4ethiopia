from odoo.exceptions import AccessError, ValidationError

from .common import SocialMarketingCommon


class TestAttribution(SocialMarketingCommon):

    def test_lead_keeps_standard_source_and_syncs_utm(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        post = self.create_post(campaign, self.facebook, self.account_training_fb, self.user_training)
        source = self.env['utm.source'].create({'name': 'September Promotion Source'})
        lead = self.Lead.create({
            'name': 'ABC PLC',
            'type': 'lead',
            'partner_id': self.partner.id,
            'company_id': self.company_training.id,
            'social_post_id': post.id,
            'source_id': source.id,
            'user_id': self.user_training.id,
        })
        self.assertEqual(lead.marketing_campaign_id, campaign)
        self.assertEqual(lead.social_platform_id, self.facebook)
        self.assertEqual(lead.social_account_id, self.account_training_fb)
        self.assertEqual(lead.social_post_id, post)
        self.assertEqual(lead.source_id, source)
        self.assertEqual(lead.campaign_id, campaign.utm_campaign_id)
        self.assertEqual(lead.medium_id, self.facebook.medium_id)
        self.assertEqual(campaign.lead_count, 1)
        self.assertEqual(post.lead_count, 1)

    def test_explicit_utm_campaign_is_not_replaced(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        other_utm = self.env['utm.campaign'].create({'title': 'Manual UTM'})
        lead = self.Lead.create({
            'name': 'Manual source lead',
            'type': 'lead',
            'company_id': self.company_training.id,
            'marketing_campaign_id': campaign.id,
            'campaign_id': other_utm.id,
        })
        self.assertEqual(lead.campaign_id, other_utm)
        self.assertEqual(lead.marketing_campaign_id, campaign)

    def test_unrelated_write_does_not_clear_medium(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        direct = self.env['utm.medium'].search([('name', '=', 'Direct')], limit=1)
        if not direct:
            direct = self.env['utm.medium'].create({'name': 'Direct'})
        lead = self.Lead.create({
            'name': 'Keep medium',
            'type': 'lead',
            'company_id': self.company_training.id,
            'marketing_campaign_id': campaign.id,
            'medium_id': direct.id,
        })
        lead.write({'description': 'Updated notes'})
        self.assertEqual(lead.medium_id, direct)

    def test_cross_company_attribution_is_rejected(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        with self.assertRaises(ValidationError):
            self.Lead.create({
                'name': 'Wrong company',
                'type': 'lead',
                'company_id': self.company_technology.id,
                'marketing_campaign_id': campaign.id,
            })

    def test_revenue_follows_lead_to_confirmed_sale(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        post = self.create_post(campaign, self.facebook, self.account_training_fb, self.user_training)
        lead = self.Lead.create({
            'name': 'ABC PLC',
            'type': 'opportunity',
            'partner_id': self.partner.id,
            'company_id': self.company_training.id,
            'marketing_campaign_id': campaign.id,
            'social_platform_id': self.facebook.id,
            'social_post_id': post.id,
            'user_id': self.user_training.id,
            'expected_revenue': 1500.0,
        })
        order = self.Order.create({
            'partner_id': self.partner.id,
            'company_id': self.company_training.id,
            'opportunity_id': lead.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_uom_qty': 2,
                'price_unit': 1500.0,
                'product_uom_id': self.product.uom_id.id,
                'tax_ids': [(6, 0, [])],
            })],
        })
        self.assertEqual(order.marketing_campaign_id, campaign)
        self.assertEqual(order.social_platform_id, self.facebook)
        self.assertEqual(order.social_post_id, post)
        self.assertEqual(campaign.revenue_total, 0.0)
        self.assertEqual(lead.marketing_revenue, 0.0)
        order.action_confirm()
        self.assertEqual(order.state, 'sale')
        self.assertEqual(lead.marketing_revenue, 3000.0)
        self.assertEqual(campaign.revenue_total, 3000.0)
        self.assertEqual(campaign.sale_order_count, 1)
        self.assertEqual(campaign.opportunity_count, 1)
        lead.action_set_won()
        self.assertEqual(lead.won_status, 'won')
        self.assertEqual(campaign.won_count, 1)
        grouped = self.Lead._read_group(
            [('marketing_campaign_id', '=', campaign.id)],
            ['marketing_campaign_id', 'social_platform_id'],
            ['marketing_revenue:sum', '__count'],
        )
        self.assertEqual(grouped[0][0], campaign)
        self.assertEqual(grouped[0][1], self.facebook)
        self.assertEqual(grouped[0][2], 3000.0)
        sales = self.Order._read_group(
            [('marketing_campaign_id', '=', campaign.id), ('state', '=', 'sale')],
            ['marketing_campaign_id'],
            ['amount_untaxed:sum'],
        )
        self.assertEqual(sales[0][1], 3000.0)

    def test_smart_buttons_open_the_linked_records(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        post = self.create_post(campaign, self.facebook, self.account_training_fb, self.user_training)
        lead = self.Lead.create({
            'name': 'ABC PLC',
            'type': 'lead',
            'company_id': self.company_training.id,
            'social_post_id': post.id,
        })
        self.assertEqual(lead.action_view_marketing_campaign()['res_id'], campaign.id)
        self.assertEqual(lead.action_view_social_post()['res_id'], post.id)
        self.assertEqual(post.action_view_campaign()['res_id'], campaign.id)
        self.assertEqual(post.action_view_leads()['domain'], [('social_post_id', '=', post.id)])


class TestSecurity(SocialMarketingCommon):

    def test_company_user_sees_only_allowed_companies(self):
        training = self.create_campaign(self.company_training, self.user_training, name='Training campaign')
        technology = self.create_campaign(self.company_technology, self.user_technology, name='Technology campaign')
        training_post = self.create_post(training, self.facebook, self.account_training_fb, self.user_training, name='Training Facebook', planned_date='2026-09-25')
        technology_post = self.create_post(
            technology,
            self.linkedin,
            self.account_technology_li,
            self.user_technology,
            name='Technology LinkedIn',
            planned_date='2026-09-26',
        )
        visible = self.Campaign.with_user(self.user_training).search([])
        self.assertIn(training, visible)
        self.assertNotIn(technology, visible)
        with self.assertRaises(AccessError):
            technology.with_user(self.user_training).read(['name'])
        posts = self.Post.with_user(self.user_training).search([])
        self.assertIn(training_post, posts)
        self.assertNotIn(technology_post, posts)
        group_campaigns = self.Campaign.with_user(self.user_group).search([])
        self.assertIn(training, group_campaigns)
        self.assertIn(technology, group_campaigns)
        hidden_revenue = self.Campaign.with_user(self.user_training)._read_group(
            [('id', '=', technology.id)],
            ['company_id'],
            ['revenue_total:sum'],
        )
        self.assertFalse(hidden_revenue)

    def test_user_edits_assigned_records_and_manager_edits_all(self):
        campaign = self.create_campaign(self.company_training, self.user_training)
        campaign.with_user(self.user_training).write({'objective': 'Updated by owner'})
        self.assertEqual(campaign.objective, 'Updated by owner')
        with self.assertRaises(AccessError):
            campaign.with_user(self.user_technology).write({'objective': 'Not mine'})
        campaign.with_user(self.manager).write({'objective': 'Updated by manager'})
        self.assertEqual(campaign.objective, 'Updated by manager')

    def test_only_administrator_configures_platforms_and_accounts(self):
        with self.assertRaises(AccessError):
            self.Platform.with_user(self.user_training).create({'name': 'Threads', 'code': 'threads'})
        with self.assertRaises(AccessError):
            self.facebook.with_user(self.manager).write({'name': 'Meta'})
        with self.assertRaises(AccessError):
            self.ContentType.with_user(self.manager).create({'name': 'Reel', 'code': 'reel'})
        created = self.Platform.with_user(self.admin_marketing).create({'name': 'Threads', 'code': 'threads'})
        self.assertTrue(created.medium_id)
        self.facebook.with_user(self.user_training).read(['name'])

    def test_reporting_menus_are_limited_to_managers(self):
        reporting = self.env.ref('bls_social_marketing.menu_reporting')
        configuration = self.env.ref('bls_social_marketing.menu_configuration')
        manager_group = self.env.ref('bls_social_marketing.group_social_marketing_manager')
        admin_group = self.env.ref('bls_social_marketing.group_social_marketing_administrator')
        self.assertIn(manager_group, reporting.group_ids)
        self.assertIn(admin_group, configuration.group_ids)
        for xmlid in (
            'bls_social_marketing.menu_marketing_campaigns',
            'bls_social_marketing.menu_content_plan',
            'bls_social_marketing.menu_social_posts',
            'bls_social_marketing.menu_marketing_calendar',
            'bls_social_marketing.menu_campaign_analysis',
            'bls_social_marketing.menu_post_analysis',
            'bls_social_marketing.menu_lead_revenue_analysis',
            'bls_social_marketing.menu_social_platforms',
            'bls_social_marketing.menu_social_accounts',
        ):
            self.assertTrue(self.env.ref(xmlid))

from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class SocialMarketingCommon(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(
            cls.env.context,
            tracking_disable=True,
            mail_create_nolog=True,
            mail_notrack=True,
        ))
        cls.Campaign = cls.env['bls.marketing.campaign']
        cls.Post = cls.env['bls.social.post']
        cls.Platform = cls.env['bls.social.platform']
        cls.Account = cls.env['bls.social.account']
        cls.ContentType = cls.env['bls.social.content.type']
        cls.Document = cls.env['bls.marketing.document']
        cls.Lead = cls.env['crm.lead']
        cls.Order = cls.env['sale.order']

        cls.company_training = cls.env['res.company'].create({'name': 'Smart Training Institute'})
        cls.company_technology = cls.env['res.company'].create({'name': 'Smart Technologies'})
        cls.company_properties = cls.env['res.company'].create({'name': 'Smart Properties'})

        cls.user_training = cls._make_user('mkt_training', 'bls_social_marketing.group_social_marketing_user', cls.company_training)
        cls.user_technology = cls._make_user('mkt_technology', 'bls_social_marketing.group_social_marketing_user', cls.company_technology)
        cls.user_group = cls._make_user(
            'mkt_group',
            'bls_social_marketing.group_social_marketing_user',
            cls.company_training,
            cls.company_technology,
        )
        cls.manager = cls._make_user('mkt_manager', 'bls_social_marketing.group_social_marketing_manager', cls.company_training, cls.company_technology)
        cls.admin_marketing = cls._make_user(
            'mkt_admin',
            'bls_social_marketing.group_social_marketing_administrator',
            cls.company_training,
            cls.company_technology,
            cls.company_properties,
        )

        cls.facebook = cls.env.ref('bls_social_marketing.social_platform_facebook')
        cls.linkedin = cls.env.ref('bls_social_marketing.social_platform_linkedin')
        cls.instagram = cls.env.ref('bls_social_marketing.social_platform_instagram')
        cls.content_promotion = cls.env.ref('bls_social_marketing.content_type_promotion')
        cls.content_image = cls.env.ref('bls_social_marketing.content_type_image')

        cls.account_training_fb = cls.Account.create({
            'name': 'Smart Training Facebook',
            'platform_id': cls.facebook.id,
            'company_id': cls.company_training.id,
            'profile_url': 'https://facebook.example/smart-training',
            'user_id': cls.user_training.id,
        })
        cls.account_technology_li = cls.Account.create({
            'name': 'Smart Technologies LinkedIn',
            'platform_id': cls.linkedin.id,
            'company_id': cls.company_technology.id,
            'user_id': cls.user_technology.id,
        })
        cls.partner = cls.env['res.partner'].create({'name': 'ABC PLC'})
        cls.product = cls.env['product.product'].create({
            'name': 'Website Development Package',
            'type': 'service',
            'list_price': 1500.0,
        })

    @classmethod
    def _make_user(cls, login, group_xmlid, *companies):
        group = cls.env.ref(group_xmlid)
        return cls.env['res.users'].with_context(no_reset_password=True, tracking_disable=True).create({
            'name': login,
            'login': login,
            'email': f'{login}@example.com',
            'tz': 'UTC',
            'group_ids': [(6, 0, [group.id])],
            'company_id': companies[0].id,
            'company_ids': [(6, 0, [company.id for company in companies])],
        })

    @classmethod
    def create_campaign(cls, company, user, name='Website Development Campaign', **extra):
        vals = {
            'name': name,
            'company_id': company.id,
            'user_id': user.id,
            'date_start': '2026-09-01',
            'date_end': '2026-09-30',
            'objective': 'Generate qualified leads',
            'target_audience': 'Corporate buyers',
            'budget': 5000.0,
        }
        vals.update(extra)
        return cls.Campaign.create(vals)

    @classmethod
    def create_post(cls, campaign, platform, account, user, name='September Promotion', planned_date='2026-09-25', **extra):
        vals = {
            'name': name,
            'company_id': campaign.company_id.id,
            'campaign_id': campaign.id,
            'platform_id': platform.id,
            'account_id': account.id,
            'content_type_id': cls.content_promotion.id,
            'caption': 'Join the September promotion.',
            'planned_date': planned_date,
            'planned_time': 9.5,
            'user_id': user.id,
        }
        vals.update(extra)
        return cls.Post.create(vals)

    def confirm_order(self, lead, amount=1500.0):
        order = self.Order.create({
            'partner_id': self.partner.id,
            'company_id': lead.company_id.id,
            'opportunity_id': lead.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_uom_qty': 1,
                'price_unit': amount,
                'product_uom_id': self.product.uom_id.id,
                'tax_ids': [(6, 0, [])],
            })],
        })
        order.action_confirm()
        return order

    def future(self, hours=1):
        start = fields.Datetime.now()
        return start, start + timedelta(hours=hours)

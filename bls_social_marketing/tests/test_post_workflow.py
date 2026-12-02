from odoo.exceptions import AccessError, UserError, ValidationError

from .common import SocialMarketingCommon


class TestPostWorkflow(SocialMarketingCommon):

    def setUp(self):
        super().setUp()
        self.campaign = self.create_campaign(self.company_training, self.user_training)
        self.post = self.create_post(self.campaign, self.facebook, self.account_training_fb, self.user_training)

    def test_happy_path_updates_approval_and_publication(self):
        self.post.with_user(self.user_training).action_submit()
        self.assertEqual(self.post.state, 'to_approve')
        self.assertEqual(self.post.approval_status, 'to_approve')
        self.post.with_user(self.manager).action_approve()
        self.assertEqual(self.post.approval_status, 'approved')
        self.post.with_user(self.user_training).action_schedule()
        self.assertEqual(self.post.state, 'scheduled')
        self.assertEqual(self.post.publication_status, 'scheduled')
        self.post.with_user(self.user_training).action_mark_published()
        self.assertEqual(self.post.state, 'published')
        self.assertEqual(self.post.publication_status, 'published')
        self.assertTrue(self.post.actual_publish_date)

    def test_mark_published_from_approved_keeps_existing_date(self):
        self.post.action_submit()
        self.post.with_user(self.manager).action_approve()
        self.post.actual_publish_date = '2026-09-25'
        self.post.action_mark_published()
        self.assertEqual(str(self.post.actual_publish_date), '2026-09-25')

    def test_user_cannot_approve_or_reject(self):
        self.post.with_user(self.user_training).action_submit()
        with self.assertRaises(AccessError):
            self.post.with_user(self.user_training).action_approve()
        with self.assertRaises(AccessError):
            self.post.with_user(self.user_training).write({'state': 'rejected', 'reject_reason': 'No'})

    def test_reject_requires_reason_and_allows_resubmit(self):
        self.post.action_submit()
        with self.assertRaises(UserError):
            self.post.with_user(self.manager).action_reject(False)
        wizard = self.env['bls.social.post.reject'].with_user(self.manager).create({
            'post_ids': [(6, 0, self.post.ids)],
            'reason': 'Rewrite the offer.',
        })
        wizard.action_reject()
        self.assertEqual(self.post.state, 'rejected')
        self.assertEqual(self.post.reject_reason, 'Rewrite the offer.')
        self.post.with_user(self.user_training).action_submit()
        self.assertEqual(self.post.state, 'to_approve')
        self.assertFalse(self.post.reject_reason)

    def test_cannot_skip_approval_or_schedule_without_a_date(self):
        with self.assertRaises(UserError):
            self.post.action_schedule()
        with self.assertRaises(UserError):
            self.post.action_mark_published()
        self.post.action_submit()
        self.post.with_user(self.manager).action_approve()
        self.post.planned_date = False
        with self.assertRaises(UserError):
            self.post.action_schedule()

    def test_submit_requires_caption_platform_and_type(self):
        bare = self.Post.create({
            'name': 'Empty draft',
            'company_id': self.company_training.id,
            'user_id': self.user_training.id,
        })
        with self.assertRaises(UserError):
            bare.action_submit()

    def test_cancel_published_post_is_blocked_and_copy_restarts(self):
        self.post.action_submit()
        self.post.with_user(self.manager).action_approve()
        self.post.action_mark_published()
        with self.assertRaises(UserError):
            self.post.action_cancel()
        with self.assertRaises(UserError):
            self.post.unlink()
        copied = self.post.copy()
        self.assertEqual(copied.state, 'draft')
        self.assertNotEqual(copied.reference, self.post.reference)
        self.assertFalse(copied.actual_publish_date)
        self.assertFalse(copied.likes)

    def test_company_and_platform_must_match(self):
        with self.assertRaises(ValidationError):
            self.create_post(
                self.campaign,
                self.linkedin,
                self.account_training_fb,
                self.user_training,
                name='Wrong platform',
            )
        with self.assertRaises(ValidationError):
            self.Post.create({
                'name': 'Wrong company',
                'company_id': self.company_technology.id,
                'campaign_id': self.campaign.id,
                'user_id': self.user_technology.id,
            })

    def test_planned_time_and_calendar_datetime(self):
        self.assertEqual(str(self.post.planned_date), '2026-09-25')
        self.assertTrue(self.post.planned_datetime)
        self.assertEqual(self.post.planned_datetime.strftime('%Y-%m-%d %H:%M'), '2026-09-25 09:30')
        with self.assertRaises(ValidationError):
            self.post.planned_time = 24

    def test_configurable_content_type_and_custom_platform(self):
        story = self.ContentType.with_user(self.admin_marketing).create({
            'name': 'Story',
            'code': 'Story',
        })
        self.assertEqual(story.code, 'story')
        mastodon = self.Platform.with_user(self.admin_marketing).create({
            'name': 'Mastodon',
            'code': 'Mastodon',
        })
        self.assertEqual(mastodon.code, 'mastodon')
        self.assertTrue(mastodon.medium_id)
        self.assertEqual(mastodon.medium_id.name, 'Mastodon')
        account = self.Account.with_user(self.admin_marketing).create({
            'name': 'Training Mastodon',
            'platform_id': mastodon.id,
            'company_id': self.company_training.id,
            'user_id': self.user_training.id,
        })
        post = self.create_post(
            self.campaign,
            mastodon,
            account,
            self.user_training,
            name='Story post',
            content_type_id=story.id,
        )
        self.assertEqual(post.content_type_id, story)
        self.assertEqual(post.platform_id, mastodon)
        platform_field = self.env['ir.model.fields'].search([
            ('model', '=', 'bls.social.post'),
            ('name', '=', 'platform_id'),
        ])
        self.assertEqual(platform_field.ttype, 'many2one')

    def test_manual_metrics_can_be_aggregated(self):
        self.post.write({'reach': 100, 'impressions': 80, 'clicks': 5, 'likes': 4, 'comments': 1, 'shares': 2, 'followers_gained': 3})
        with self.assertRaises(ValidationError):
            self.post.likes = -1
        grouped = self.Post._read_group(
            [('id', '=', self.post.id)],
            ['platform_id'],
            ['reach:sum', 'likes:sum'],
        )
        self.assertEqual(grouped[0][1], 100)
        self.assertEqual(grouped[0][2], 4)

    def test_seeded_platforms_are_data_not_code(self):
        codes = set(self.Platform.search([]).mapped('code'))
        self.assertTrue({'facebook', 'instagram', 'linkedin', 'tiktok', 'youtube', 'x', 'telegram'} <= codes)

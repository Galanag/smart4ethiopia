from odoo import fields, models


class BlsSocialAccount(models.Model):
    _name = 'bls.social.account'
    _description = 'Social Account'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name, id'
    _check_company_auto = True

    name = fields.Char(string='Account Name', required=True, tracking=True)
    platform_id = fields.Many2one(
        'bls.social.platform',
        string='Platform',
        required=True,
        ondelete='restrict',
        tracking=True,
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
        tracking=True,
    )
    profile_url = fields.Char(string='Page / Profile URL')
    user_id = fields.Many2one(
        'res.users',
        string='Responsible User',
        default=lambda self: self.env.user,
        tracking=True,
        domain=[('share', '=', False)],
    )
    active = fields.Boolean(default=True)
    notes = fields.Text()

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class BlsMarketingDocument(models.Model):
    _name = 'bls.marketing.document'
    _description = 'Marketing Document'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    campaign_id = fields.Many2one(
        'bls.marketing.campaign',
        string='Campaign',
        check_company=True,
        ondelete='cascade',
        index=True,
    )
    post_id = fields.Many2one(
        'bls.social.post',
        string='Social Post',
        check_company=True,
        ondelete='cascade',
        index=True,
    )
    category = fields.Selection(
        selection=[
            ('material', 'Marketing Material'),
            ('image', 'Image'),
            ('video', 'Video'),
            ('brief', 'Campaign Brief'),
            ('design', 'Design'),
            ('agreement', 'Agreement'),
            ('other', 'Other'),
        ],
        string='Category',
        required=True,
        default='other',
        tracking=True,
    )
    datas = fields.Binary(string='File', attachment=True)
    filename = fields.Char(string='Filename')
    user_id = fields.Many2one(
        'res.users',
        string='Responsible User',
        default=lambda self: self.env.user,
        domain=[('share', '=', False)],
    )
    notes = fields.Text()

    @api.onchange('post_id')
    def _onchange_post_id(self):
        if self.post_id:
            self.campaign_id = self.post_id.campaign_id
            self.company_id = self.post_id.company_id

    @api.onchange('campaign_id')
    def _onchange_campaign_id(self):
        if self.campaign_id:
            self.company_id = self.campaign_id.company_id
            if self.post_id and self.post_id.campaign_id != self.campaign_id:
                self.post_id = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._fill_links(vals)
        return super().create(vals_list)

    def write(self, vals):
        vals = dict(vals)
        if len(self) == 1:
            merged = {
                'post_id': vals.get('post_id', self.post_id.id),
                'campaign_id': vals.get('campaign_id', self.campaign_id.id),
                'company_id': vals.get('company_id', self.company_id.id),
            }
            if 'post_id' in vals or 'campaign_id' in vals:
                self._fill_links(merged)
                vals.update(merged)
        return super().write(vals)

    @api.model
    def _fill_links(self, vals):
        if vals.get('post_id'):
            post = self.env['bls.social.post'].browse(vals['post_id'])
            if not vals.get('campaign_id'):
                vals['campaign_id'] = post.campaign_id.id
            if not vals.get('company_id'):
                vals['company_id'] = post.company_id.id
        elif vals.get('campaign_id') and not vals.get('company_id'):
            campaign = self.env['bls.marketing.campaign'].browse(vals['campaign_id'])
            vals['company_id'] = campaign.company_id.id

    @api.constrains('campaign_id', 'post_id', 'company_id')
    def _check_links(self):
        for document in self:
            if not document.campaign_id and not document.post_id:
                raise ValidationError(_('Link the document to a campaign or a social post.'))
            if document.post_id and document.campaign_id and document.post_id.campaign_id and document.post_id.campaign_id != document.campaign_id:
                raise ValidationError(_('The document campaign does not match the social post campaign.'))
            if document.campaign_id and document.campaign_id.company_id != document.company_id:
                raise ValidationError(_('The document must use the campaign company.'))
            if document.post_id and document.post_id.company_id != document.company_id:
                raise ValidationError(_('The document must use the social post company.'))

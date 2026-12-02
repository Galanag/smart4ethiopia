from odoo import api, fields, models


class BlsSocialPlatform(models.Model):
    _name = 'bls.social.platform'
    _description = 'Social Platform'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    color = fields.Integer(string='Color')
    medium_id = fields.Many2one(
        'utm.medium',
        string='CRM Medium',
        help='Standard CRM medium reused when a lead is attributed to this platform.',
    )

    _code_unique = models.Constraint(
        'UNIQUE(code)',
        'The platform code must be unique.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('code'):
                vals['code'] = vals['code'].strip().lower()
        platforms = super().create(vals_list)
        platforms._link_crm_medium()
        return platforms

    def write(self, vals):
        if vals.get('code'):
            vals['code'] = vals['code'].strip().lower()
        return super().write(vals)

    def _link_crm_medium(self):
        """Reuse a CRM medium with the same name, or create one. Never assumes a fixed platform list."""
        Medium = self.env['utm.medium']
        for platform in self.filtered(lambda item: not item.medium_id and item.name):
            medium = Medium.search([('name', '=', platform.name)], limit=1)
            if not medium:
                medium = Medium.create({'name': platform.name})
            platform.medium_id = medium

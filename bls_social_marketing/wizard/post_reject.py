from odoo import _, fields, models
from odoo.exceptions import UserError


class BlsSocialPostReject(models.TransientModel):
    _name = 'bls.social.post.reject'
    _description = 'Reject Social Post'

    post_ids = fields.Many2many('bls.social.post', string='Posts', required=True)
    reason = fields.Text(required=True)

    def action_reject(self):
        self.ensure_one()
        if not self.reason:
            raise UserError(_('A rejection reason is required.'))
        self.post_ids.action_reject(self.reason)
        return {'type': 'ir.actions.act_window_close'}

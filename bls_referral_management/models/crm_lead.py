from odoo import api, fields, models, _


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    referral_id = fields.Many2one('bls.referral', string='Referral', tracking=True, check_company=True)
    referrer_id = fields.Many2one('res.partner', string='Referrer', tracking=True, check_company=True)

    def action_view_referral(self):
        self.ensure_one()
        if not self.referral_id:
            return False
        return {'type': 'ir.actions.act_window', 'name': _('Referral'), 'res_model': 'bls.referral',
                'view_mode': 'form', 'res_id': self.referral_id.id, 'target': 'current'}

    @api.model_create_multi
    def create(self, vals_list):
        leads = super().create(vals_list)
        for lead in leads:
            if lead.referral_id:
                lead.referral_id.write({'crm_lead_id': lead.id, 'status': 'in_progress'})
        return leads

    def write(self, vals):
        res = super().write(vals)
        for lead in self:
            if lead.referral_id:
                if lead.stage_id.is_won:
                    lead.referral_id.status = 'converted'
                elif lead.active is False:
                    lead.referral_id.status = 'lost'
                elif lead.referral_id.status == 'submitted':
                    lead.referral_id.status = 'in_progress'
        return res

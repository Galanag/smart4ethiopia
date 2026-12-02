from odoo import _, api, fields, models


class BlsMarketingDocumentMixin(models.AbstractModel):
    """Navigation to marketing files and, when installed, bls.document records."""

    _name = 'bls.marketing.document.mixin'
    _description = 'Marketing Document Navigation'

    has_external_documents = fields.Boolean(compute='_compute_has_external_documents')

    def _marketing_document_domain(self):
        self.ensure_one()
        return []

    def _marketing_document_context(self):
        self.ensure_one()
        return {}

    @api.depends('company_id')
    def _compute_has_external_documents(self):
        available = self._external_document_available()
        for record in self:
            record.has_external_documents = available

    def _external_document_available(self):
        """True when bls_document_management exposes a model we can filter."""
        if 'bls.document' not in self.env.registry:
            return False
        field_names = self.env['bls.document']._fields
        if self._name == 'bls.marketing.campaign' and 'campaign_id' in field_names:
            return True
        if self._name == 'bls.social.post' and 'post_id' in field_names:
            return True
        return 'res_model' in field_names and 'res_id' in field_names

    def _external_document_action(self):
        self.ensure_one()
        if not self._external_document_available():
            return False
        document_model = self.env['bls.document']
        field_names = document_model._fields
        context = {}
        if self._name == 'bls.marketing.campaign' and 'campaign_id' in field_names:
            domain = [('campaign_id', '=', self.id)]
            context['default_campaign_id'] = self.id
        elif self._name == 'bls.social.post' and 'post_id' in field_names:
            domain = [('post_id', '=', self.id)]
            context['default_post_id'] = self.id
        else:
            domain = [('res_model', '=', self._name), ('res_id', '=', self.id)]
            context['default_res_model'] = self._name
            context['default_res_id'] = self.id
        if 'company_id' in field_names and 'company_id' in self._fields and self.company_id:
            context['default_company_id'] = self.company_id.id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Documents'),
            'res_model': 'bls.document',
            'view_mode': 'list,form',
            'domain': domain,
            'context': context,
        }

    def action_view_documents(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Documents'),
            'res_model': 'bls.marketing.document',
            'view_mode': 'list,form',
            'domain': self._marketing_document_domain(),
            'context': self._marketing_document_context(),
        }

    def action_view_external_documents(self):
        self.ensure_one()
        action = self._external_document_action()
        if not action:
            return False
        return action

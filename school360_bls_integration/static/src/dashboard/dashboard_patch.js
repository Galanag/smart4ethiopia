/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { School360Dashboard } from "@school360_dashboard/components/dashboard/dashboard";

patch(School360Dashboard.prototype, {
    getBLS() {
        const bls = (this.state.data && this.state.data.bls) || {};
        return {
            active_documents: bls.active_documents || 0,
            campus_properties: bls.campus_properties || 0,
            open_maintenance: bls.open_maintenance || 0,
            admission_referrals: bls.admission_referrals || 0,
            marketing_campaigns: bls.marketing_campaigns || 0,
            upcoming_events: bls.upcoming_events || 0,
        };
    },
});

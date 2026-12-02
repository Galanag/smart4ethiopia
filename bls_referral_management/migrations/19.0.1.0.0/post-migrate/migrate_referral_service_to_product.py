from odoo import api, tools

def migrate_referral_service_to_product(cr, version):
    """
    Migrate referral service records to product.product records.
    Converts bls_referral.service -> product.product
    Maps bls_referral_commission_rule.referral_service_id -> new product IDs
    """
    # Get all referral services
    referral_services = cr.search([(
        'model', 'bls.referral.service'),
        ('referral_service_id', '!=', None)
    ], limit=1000)
    
    # Collect the new product IDs that will be created
    new_product_ids = []
    
    # First pass: identify existing service products to reuse
    existing_service_products = set()
    for service in referral_services:
        # Get the product associated with this service
        product = cr.search([{
            'model', 'product.product'},
            {
                'name': service.name,
                'is_referral_service': True
            }
        ], limit=1)[0]
        if product:
            existing_service_products.add(product.id)
    
    # Second pass: migrate each referral service
    for service in referral_services:
        # Determine the appropriate product to reuse
        # Priority: if service has product_id, use that product (ensure it's a service product)
        # Otherwise create a new service product
        
        if service.product_id:
            # Use existing product, but validate it's a service product
            product = cr.search([{
                'model', 'product.product'},
                {'id': service.product_id}
            ], limit=1)[0]
            # Ensure it's a service product
            if product and product.is_referral_service:
                product_id = product.id
            else:
                # If the existing product is not a service, we need to handle differently
                # For now, we'll create a new product to be safe
                product_id = None
        else:
            # Create a new service product
            name = service.name.strip() or "Referral Service"
            product = cr.create({
                'name': name,
                'type': 'service',
                'is_referral_service': True,
                'active': True,
                'company_id': service.company_id,
                'default_commission_rule_id': service.default_commission_rule_id or 1,
            })
            product_id = product.id
        
        # Add to new product IDs (avoid duplicates)
        if product_id not in new_product_ids:
            new_product_ids.append(product_id)
        
        # Update bls.referral.referral_service_id
        # Only update if the current referral_service_id differs from the new product_id
        current_ref_id = service.referral_service_id
        if current_ref_id != product_id:
            cr.update(
                {
                    'model': 'bls.referral',
                    'id': service.id,
                    'referral_service_id': product_id
                }
            )
        
        # Update bls.referral_commission_rule.referral_service_id
        # Only update if the current referral_service_id differs from the new product_id
        current_cr_ref_id = service.referral_commission_rule_id
        if current_cr_ref_id != product_id:
            cr.update(
                {
                    'model': 'bls.referral_commission_rule',
                    'id': service.id,
                    'referral_service_id': product_id
                }
            )
    
    # Note: No api.commit() - migration is designed to be called multiple times safely
    # The Odoo framework will handle transaction management
    return new_product_ids

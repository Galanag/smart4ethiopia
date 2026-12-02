### Task Documentation: Generic Document Management Module (`bls_document_management`)

**What was done**
Developed a fully generic, reusable Document Management module for Odoo 19 Community. The module allows users to upload files, classify them by folders, document types, and tags, and dynamically link them to any record in the database without hardcoded dependencies.

**How it works**
* **File Storage:** A custom `file_data` (Binary) field allows direct file uploads from the form view. Overridden `compute`, `inverse`, and `create` methods automatically proxy this binary data into Odoo's core `ir.attachment` registry to keep storage native.
* **Generic Linking:** The "Related Record" utilizes a `fields.Reference` field, allowing documents to link to *any* Odoo model dynamically. 
* **Access Control:** Folder access is governed by a `visibility` field ('public' vs 'private' with explicit `member_ids`). Access is enforced via `ir.rule` based on three security groups: Document User, Manager, and Administrator.
* **Expiry Tracking:** An automated Scheduled Action (`ir.cron`) calculates upcoming expiries based on `expiry_date` and `reminder_days`. It uses `mail.activity.mixin` to spawn an Odoo Activity in the Responsible User's inbox.

**Important changes or configurations**
* **Reference Dropdown (`sudo` usage):** Populating the `fields.Reference` dropdown requires querying the `ir.model` table. Because standard users lack read access to `ir.model`, the selection method (`_selection_target_model`) explicitly uses `.sudo()` to bypass ACLs so the form loads properly for non-admins.
* **Group By Model Support:** A computed `res_model_id` field operates quietly in the background. This was specifically introduced to support "Group By Related Model" in the search views, as Odoo cannot natively group a `Reference` field by its model prefix.

**Any limitations or things to be aware of**
* **Kanban Display Constraints:** Standard Odoo Community Kanban views render a single model. Therefore, selecting a Folder in the left-hand search panel filters the documents shown on the right, but it does *not* display mixed "Folder Cards" within the main document view.
* **File Size Limits:** Uploads are processed through standard Binary fields in the web client, meaning extremely large files may hit standard server or proxy memory timeout limits.

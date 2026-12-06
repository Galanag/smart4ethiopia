# Ethiopia Administrative Areas for Odoo 19

This module adds a cascading administrative address hierarchy to **Contacts** and **CRM Leads/Opportunities**:

**Country -> Region -> Zone -> Woreda -> Kebele**

It is targeted at Odoo 19 and depends on `base` and `crm`.

## CSV file location

The module reads the bundled source file from this exact path:

```text
ethiopia_administrative_area/data/Ethiopia_AdminBoundaries.csv
```

The supplied `Ethiopia_AdminBoundaries.csv` is already included in that folder in this ZIP. If you replace it with an updated CSV, keep the same filename and path, preserve the UTF-8 encoding, and keep the column headers used by the importer.

## Import behavior

- On the first installation, the module automatically imports the bundled CSV using its Odoo 19 `post_init_hook`.
- To reload an updated CSV later, replace the file at the path above, then open **Ethiopian Administrative Areas -> Import / Reload CSV** as an Odoo Settings Administrator. A CSV-only replacement does not normally require a module upgrade or server restart.
- When upgrading from the earlier 19.0.2 starter version, run **Import / Reload CSV** once after upgrading. The importer reuses matching Region/Zone records and archives unmatched ET-prefixed starter records so old placeholder entries do not clutter the dropdowns.
- The importer is repeatable: it updates records by source code and creates missing records. It does not delete manually created records that have no source code.
- The same Region/Zone/Woreda/Kebele can appear in many CSV rows. The importer deduplicates using source codes and their parent hierarchy. Each record gets a unique internal key while the original source code is retained in **Source CSV Code**.
- Where multiple spellings occur for the same source code, the most frequent spelling is used as the dropdown label. Other spellings are retained in the record's **Other Names in Source CSV** field. If different source codes have the same name within one parent, the source code is appended to the dropdown label to keep those entries distinct.
- CSV field mapping: Regions use `R_NAME` / `R_CODE`; Zones use `Z_NAME` / `Z_CODE` (except Addis Ababa, which uses `T_NAME` / `T_CODE`); Woredas use `W_NAME` / `W_CODE` (except Addis Ababa, which uses `KK_NAME` / `KK_CODE`); Kebeles use `RK_NAME` / `RK_CODE` (except Addis Ababa, which uses `UK_NAME` / `UK_CODE`).
- The supplied Dire Dawa rows have a zone code (`1501`) but no zone name. The importer uses the explicit label **Zone 1501** rather than inventing a geographic name.
- The supplied CSV contains 15,670 rows. Twelve rows do not have a usable Kebele name (although some have a Kebele code), so they cannot create Kebele entries. The remaining 15,658 rows contain usable Kebele data; one repeated parent/code combination is deduplicated, resulting in 15,657 distinct Kebele records. The importer still retains the Woreda records from those twelve rows where the Woreda data is valid.

## Installation

1. Extract the ZIP. The folder to copy is `ethiopia_administrative_area`.
2. Copy it into an Odoo 19 custom addons directory, for example:

   ```text
   /home/odoo/custom_addons/ethiopia_administrative_area/
   ```

3. Ensure the parent custom addons directory is included in `addons_path`.
4. Restart the Odoo server.
5. Update the Apps List and install **Ethiopia Administrative Areas**.
6. Open a Contact or CRM Lead/Opportunity, select **Ethiopia** in Country, then select Region, Zone, Woreda, and Kebele in order.

## Creating new locations

Internal Odoo users have read, write, create, and delete access to the four location models. The Region/Zone/Woreda/Kebele dropdowns allow quick creation and the full create/edit form. Parent fields are prefilled from the selected parent, and the forms also remain available from the **Ethiopian Administrative Areas** app menu.

The CSV import action is restricted to Settings Administrators to prevent accidental bulk reloads.

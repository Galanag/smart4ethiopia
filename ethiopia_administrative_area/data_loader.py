"""Import the bundled Ethiopia administrative boundary CSV into Odoo models."""

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from odoo.exceptions import UserError


CSV_RELATIVE_PATH = Path("data") / "Ethiopia_AdminBoundaries.csv"
REQUIRED_COLUMNS = {
    "R_NAME", "R_CODE", "Z_NAME", "Z_CODE", "W_NAME", "W_CODE",
    "RK_NAME", "RK_CODE", "T_NAME", "T_CODE", "UK_NAME", "UK_CODE",
    "KK_NAME", "KK_CODE",
}


def _clean(value):
    """Trim values and collapse whitespace without changing source spelling."""
    return re.sub(r"\s+", " ", str(value or "").strip())


def _valid_code(value):
    value = _clean(value)
    return value if value and value != "0" else False


def _preferred_name(counter):
    """Return the most frequent spelling and the other observed spellings."""
    if not counter:
        return False, False
    ranked = sorted(counter.items(), key=lambda item: (-item[1], item[0].casefold(), item[0]))
    canonical = ranked[0][0]
    aliases = sorted((name for name, _count in ranked[1:]), key=str.casefold)
    return canonical, "\n".join(aliases) or False


def _disambiguated_names(label_counters, parent_key_length, source_codes):
    """Add source-code suffixes only when distinct units share one parent/name."""
    preferred = {key: _preferred_name(counter) for key, counter in label_counters.items()}
    by_parent_name = defaultdict(list)
    for key, (name, _aliases) in preferred.items():
        if name:
            by_parent_name[(key[:parent_key_length], name.casefold())].append(key)

    result = {}
    for key, (name, aliases) in preferred.items():
        siblings = by_parent_name[(key[:parent_key_length], name.casefold())]
        display_name = name
        if len(siblings) > 1:
            source_code = source_codes.get(key) or "?"
            display_name = "%s [%s]" % (name, source_code)
        result[key] = (display_name, aliases)
    return result


def _read_csv(csv_path):
    if not csv_path.is_file():
        raise UserError(
            "The Ethiopian administrative CSV file was not found. Expected path: %s"
            % csv_path
        )

    regions = defaultdict(Counter)
    zones = defaultdict(Counter)
    woredas = defaultdict(Counter)
    kebeles = defaultdict(Counter)
    zone_source_codes = defaultdict(set)
    woreda_source_codes = defaultdict(set)
    kebele_source_codes = defaultdict(set)

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            missing_columns = REQUIRED_COLUMNS.difference(reader.fieldnames or [])
            if missing_columns:
                raise UserError(
                    "The CSV file is missing required columns: %s"
                    % ", ".join(sorted(missing_columns))
                )

            row_count = 0
            for row in reader:
                row_count += 1
                region_code = _valid_code(row.get("R_CODE"))
                region_name = _clean(row.get("R_NAME"))
                if not region_code or not region_name:
                    continue
                regions[region_code][region_name] += 1

                # Addis Ababa uses T_NAME / KK_NAME / UK_NAME for the city,
                # sub-city (Woreda level) and Kebele levels. T_CODE is the
                # Addis Ababa city identifier; Z_CODE varies in those rows and
                # is not used as the city-level Zone's source identifier.
                if region_code == "14":
                    zone_key = "ADDIS-CITY"
                    zone_name = _clean(row.get("T_NAME")) or "Addis Abeba"
                    zone_source_code = _valid_code(row.get("T_CODE"))
                    woreda_code = _valid_code(row.get("KK_CODE"))
                    woreda_name = _clean(row.get("KK_NAME"))
                    kebele_code = _valid_code(row.get("UK_CODE"))
                    kebele_name = _clean(row.get("UK_NAME"))
                else:
                    zone_source_code = _valid_code(row.get("Z_CODE"))
                    zone_key = zone_source_code
                    zone_name = _clean(row.get("Z_NAME"))
                    woreda_code = _valid_code(row.get("W_CODE"))
                    woreda_name = _clean(row.get("W_NAME"))
                    kebele_code = _valid_code(row.get("RK_CODE"))
                    kebele_name = _clean(row.get("RK_NAME"))

                # Dire Dawa has a zone code in the CSV but its zone name is blank.
                if zone_key and not zone_name:
                    zone_name = "Zone %s" % zone_key

                if zone_key and zone_name:
                    zone_key = (region_code, zone_key)
                    zones[zone_key][zone_name] += 1
                    if zone_source_code:
                        zone_source_codes[zone_key].add(zone_source_code)

                if zone_key and woreda_code and woreda_name:
                    woreda_key = (region_code, zone_key[1], woreda_code)
                    woredas[woreda_key][woreda_name] += 1
                    woreda_source_codes[woreda_key].add(woreda_code)

                    if kebele_code and kebele_name:
                        kebele_key = (region_code, zone_key[1], woreda_code, kebele_code)
                        kebeles[kebele_key][kebele_name] += 1
                        kebele_source_codes[kebele_key].add(kebele_code)

    except UnicodeDecodeError as error:
        raise UserError("The CSV file must be encoded as UTF-8.") from error
    except csv.Error as error:
        raise UserError("Could not parse the CSV file: %s" % error) from error

    if not row_count or not regions:
        raise UserError("The CSV file does not contain usable administrative records.")

    return {
        "row_count": row_count,
        "regions": regions,
        "zones": zones,
        "woredas": woredas,
        "kebeles": kebeles,
        "zone_source_codes": zone_source_codes,
        "woreda_source_codes": woreda_source_codes,
        "kebele_source_codes": kebele_source_codes,
    }


def _chunks(items, size=1000):
    for offset in range(0, len(items), size):
        yield items[offset:offset + size]


def _field_value(record, field_name):
    value = getattr(record, field_name)
    return value.id if field_name.endswith("_id") and value else value


def _upsert_records(model, specs, fallback_fields):
    """Upsert records by internal code, reusing legacy/manual parent+name matches."""
    model = model.sudo().with_context(active_test=False)
    existing = model.search([])
    records_by_code = {record.code: record for record in existing if record.code}
    records_by_fallback = {
        tuple(_field_value(record, field_name) for field_name in fallback_fields): record
        for record in existing
    }

    pending = []
    updated_count = 0
    for spec in specs:
        values = dict(spec["values"])
        record = records_by_code.get(spec["code"])
        if not record:
            record = records_by_fallback.get(spec["fallback_key"])

        if record:
            changes = {}
            for field_name, new_value in values.items():
                old_value = _field_value(record, field_name)
                if old_value != new_value:
                    changes[field_name] = new_value
            if changes:
                record.write(changes)
                updated_count += 1
            records_by_code[spec["code"]] = record
            records_by_fallback[spec["fallback_key"]] = record
        else:
            pending.append(values)

    created_count = 0
    for values_batch in _chunks(pending):
        model.create(values_batch)
        created_count += len(values_batch)

    if pending:
        existing = model.search([])
        records_by_code = {record.code: record for record in existing if record.code}

    return records_by_code, created_count, updated_count


def _archive_old_seed_records(env):
    """Hide the earlier XML-seeded ETxx records from the previous module version."""
    archived = {}
    for level, model_name in (
        ("regions", "ethiopia.administrative.region"),
        ("zones", "ethiopia.administrative.zone"),
        ("woredas", "ethiopia.administrative.woreda"),
        ("kebeles", "ethiopia.administrative.kebele"),
    ):
        model = env[model_name].sudo().with_context(active_test=False)
        legacy = model.search([
            ("code", "like", "ET%"),
            ("source_code", "=", False),
        ])
        if legacy:
            legacy.write({"active": False})
        archived[level] = len(legacy)
    return archived




def _assign_country_to_legacy_regions(env, country, region_labels):
    """Backfill Country on Region records created by the earliest module build."""
    model = env["ethiopia.administrative.region"].sudo().with_context(active_test=False)
    expected_names = {
        _preferred_name(labels)[0]
        for labels in region_labels.values()
        if _preferred_name(labels)[0]
    }
    legacy_regions = model.search([("country_id", "=", False)])
    for region in legacy_regions:
        if region.name in expected_names:
            region.write({"country_id": country.id})


def _internal_code(level, *parts):
    return "CSV-%s-%s" % (level, "-".join(str(part) for part in parts))


def import_administrative_areas(env, csv_path=None):
    """Import the CSV hierarchically; safe to run repeatedly without duplicates."""
    module_dir = Path(__file__).resolve().parent
    csv_path = Path(csv_path) if csv_path else module_dir / CSV_RELATIVE_PATH
    source = _read_csv(csv_path)

    country = env["res.country"].sudo().search([("code", "=", "ET")], limit=1)
    if not country:
        raise UserError(
            "Odoo's country list does not contain Ethiopia (country code ET). "
            "Please update the country data and try again."
        )

    stats = {"csv_rows": source["row_count"], "created": {}, "updated": {}}
    _assign_country_to_legacy_regions(env, country, source["regions"])

    region_specs = []
    for region_code, labels in sorted(source["regions"].items()):
        name, aliases = _preferred_name(labels)
        internal_code = _internal_code("REG", region_code)
        region_specs.append({
            "code": internal_code,
            "fallback_key": (country.id, name),
            "values": {
                "name": name,
                "country_id": country.id,
                "code": internal_code,
                "source_code": region_code,
                "source_aliases": aliases,
                "active": True,
            },
        })
    region_map, created, updated = _upsert_records(
        env["ethiopia.administrative.region"], region_specs, ("country_id", "name")
    )
    stats["created"]["regions"], stats["updated"]["regions"] = created, updated

    zone_display_names = _disambiguated_names(source["zones"], 1, {
        key: ", ".join(sorted(codes)) for key, codes in source["zone_source_codes"].items()
    })
    zone_specs = []
    for (region_code, zone_key), labels in sorted(source["zones"].items()):
        region_code_key = _internal_code("REG", region_code)
        region = region_map[region_code_key]
        name, aliases = zone_display_names[(region_code, zone_key)]
        source_codes = ", ".join(sorted(source["zone_source_codes"].get((region_code, zone_key), set())))
        internal_code = _internal_code("ZONE", region_code, zone_key)
        zone_specs.append({
            "code": internal_code,
            "fallback_key": (region.id, name),
            "values": {
                "name": name,
                "region_id": region.id,
                "code": internal_code,
                "source_code": source_codes or False,
                "source_aliases": aliases,
                "active": True,
            },
        })
    zone_map, created, updated = _upsert_records(
        env["ethiopia.administrative.zone"], zone_specs, ("region_id", "name")
    )
    stats["created"]["zones"], stats["updated"]["zones"] = created, updated

    woreda_display_names = _disambiguated_names(source["woredas"], 2, {
        key: key[2] for key in source["woredas"]
    })
    woreda_specs = []
    for (region_code, zone_key, woreda_code), labels in sorted(source["woredas"].items()):
        zone_internal_code = _internal_code("ZONE", region_code, zone_key)
        zone = zone_map[zone_internal_code]
        name, aliases = woreda_display_names[(region_code, zone_key, woreda_code)]
        internal_code = _internal_code("WOREDA", region_code, zone_key, woreda_code)
        woreda_specs.append({
            "code": internal_code,
            "fallback_key": (zone.id, name),
            "values": {
                "name": name,
                "zone_id": zone.id,
                "code": internal_code,
                "source_code": woreda_code,
                "source_aliases": aliases,
                "active": True,
            },
        })
    woreda_map, created, updated = _upsert_records(
        env["ethiopia.administrative.woreda"], woreda_specs, ("zone_id", "name")
    )
    stats["created"]["woredas"], stats["updated"]["woredas"] = created, updated

    kebele_display_names = _disambiguated_names(source["kebeles"], 3, {
        key: key[3] for key in source["kebeles"]
    })
    kebele_specs = []
    for (region_code, zone_key, woreda_code, kebele_code), labels in sorted(source["kebeles"].items()):
        woreda_internal_code = _internal_code("WOREDA", region_code, zone_key, woreda_code)
        woreda = woreda_map[woreda_internal_code]
        name, aliases = kebele_display_names[(region_code, zone_key, woreda_code, kebele_code)]
        internal_code = _internal_code("KEBELE", region_code, zone_key, woreda_code, kebele_code)
        kebele_specs.append({
            "code": internal_code,
            "fallback_key": (woreda.id, name),
            "values": {
                "name": name,
                "woreda_id": woreda.id,
                "code": internal_code,
                "source_code": kebele_code,
                "source_aliases": aliases,
                "active": True,
            },
        })
    _kebele_map, created, updated = _upsert_records(
        env["ethiopia.administrative.kebele"], kebele_specs, ("woreda_id", "name")
    )
    stats["created"]["kebeles"], stats["updated"]["kebeles"] = created, updated

    stats["archived_legacy"] = _archive_old_seed_records(env)
    stats["totals"] = {
        "regions": len(region_specs),
        "zones": len(zone_specs),
        "woredas": len(woreda_specs),
        "kebeles": len(kebele_specs),
    }
    return stats

"""The statements of the fetch merge that name many columns: fixed texts, every value is bound (config/scripts/check_sql.py)."""

ADD_COMPANY = "INSERT INTO issuer_company (id, issuer_code) VALUES (:id, :issuer_code)"
ADD_BOND = (
    "INSERT INTO bond_instrument ("
    "id, isin, issuer_company_id, created_at, updated_at"
    ") VALUES ("
    ":id, :isin, :issuer_company_id, :created_at, :updated_at"
    ")"
)
ADD_CHANGE = (
    "INSERT INTO instrument_change ("
    "id, bond_instrument_id, data_source_id, changed_field, old_value, new_value, changed_at"
    ") VALUES ("
    ":id, :bond_instrument_id, :data_source_id, :changed_field, :old_value, :new_value, :changed_at"
    ")"
)
ADD_RATING = (
    "INSERT INTO instrument_rating ("
    "id, bond_instrument_id, data_source_id, statement_kind, grade, rating_agency, outlook, rated_on, "
    "agency_name, rating_action, rating_watch, sent_grade, first_seen_at, last_seen_at"
    ") VALUES ("
    ":id, :bond_instrument_id, :data_source_id, :statement_kind, :grade, :rating_agency, :outlook, :rated_on, "
    ":agency_name, :rating_action, :rating_watch, :sent_grade, :first_seen_at, :last_seen_at"
    ")"
)
ADD_RUN = (
    "INSERT INTO fetch_run ("
    "id, started_at, trigger_code, finished_at, run_outcome, sources_ok, sources_failed, error_code, error_detail"
    ") VALUES ("
    ":id, :started_at, :trigger_code, :finished_at, :run_outcome, :sources_ok, :sources_failed, :error_code, "
    ":error_detail"
    ")"
)
ADD_SNAPSHOT = (
    "INSERT INTO source_snapshot ("
    "fetch_run_id, bond_instrument_id, data_source_id, fetch_outcome, fetched_at, company_name, bond_name, "
    "series, exchange, issuer_type, is_secured, face_value_minor, coupon_percent, payout_cycle, start_on, "
    "maturity_on, listing_status, credit_day, cover_percent, cover_kind, cover_description, has_early_end, "
    "call_days, payment_rank, is_deep_discount, credit_rating, rating_agency, all_ratings, has_no_end_date, "
    "error_message"
    ") VALUES ("
    ":fetch_run_id, :bond_instrument_id, :data_source_id, :fetch_outcome, :fetched_at, :company_name, "
    ":bond_name, :series, :exchange, :issuer_type, :is_secured, :face_value_minor, :coupon_percent, "
    ":payout_cycle, :start_on, :maturity_on, :listing_status, :credit_day, :cover_percent, :cover_kind, "
    ":cover_description, :has_early_end, :call_days, :payment_rank, :is_deep_discount, :credit_rating, "
    ":rating_agency, :all_ratings, :has_no_end_date, :error_message"
    ")"
)
READ_BONDS = (
    "SELECT b.isin, b.id, b.last_fetched_at, coalesce(b.changes_seen_at, 0),"
    " coalesce((SELECT min(p.saved_at) FROM bond_position p WHERE p.bond_instrument_id = b.id), 0),"
    " c.company_name, b.field_sources, b.is_unrated, b.has_no_end_date, b.field_days, "
    "b.bond_name, b.series, b.exchange, b.issuer_type, b.is_secured, b.face_value_minor, b.coupon_percent, "
    "b.payout_cycle, b.start_on, b.maturity_on, b.listing_status, b.credit_day, b.cover_percent, b.cover_kind, "
    "b.cover_description, b.has_early_end, b.call_days, b.payment_rank, b.is_deep_discount"
    " FROM bond_instrument b JOIN issuer_company c ON c.id = b.issuer_company_id"
    " WHERE b.isin IN (SELECT value FROM json_each(?))"
)
READ_RATINGS = (
    "SELECT r.bond_instrument_id, r.id, s.source_code, r.statement_kind, r.first_seen_at, r.last_seen_at, "
    "r.grade, r.rating_agency, r.outlook, r.rated_on, r.agency_name, r.rating_action, r.rating_watch, "
    "r.sent_grade"
    " FROM instrument_rating r LEFT JOIN data_source s ON s.id = r.data_source_id"
    " WHERE r.bond_instrument_id IN (SELECT value FROM json_each(?)) ORDER BY r.bond_instrument_id, r.rowid"
)
UPDATE_BOND = (
    "UPDATE bond_instrument SET "
    "bond_name = :bond_name, series = :series, exchange = :exchange, issuer_type = :issuer_type, "
    "is_secured = :is_secured, face_value_minor = :face_value_minor, coupon_percent = :coupon_percent, "
    "payout_cycle = :payout_cycle, start_on = :start_on, maturity_on = :maturity_on, "
    "listing_status = :listing_status, credit_day = :credit_day, cover_percent = :cover_percent, "
    "cover_kind = :cover_kind, cover_description = :cover_description, has_early_end = :has_early_end, "
    "call_days = :call_days, payment_rank = :payment_rank, is_deep_discount = :is_deep_discount, "
    "has_no_end_date = :has_no_end_date, is_unrated = :is_unrated, field_sources = :field_sources, "
    "field_days = :field_days, last_fetched_at = :last_fetched_at"
    " WHERE id = :id"
)
NAME_GIVERS = (  # who gave the shared name on each bond of the company; "all" gave every fact without a website of its own
    "SELECT coalesce(json_extract(field_sources, '$.company_name'), json_extract(field_sources, '$.all')) AS giver,"
    " max(json_extract(field_days, '$.company_name')) AS day FROM bond_instrument"
    " WHERE issuer_company_id = ? AND giver NOT IN (SELECT value FROM json_each(?)) GROUP BY giver ORDER BY day DESC, giver"
)
SHARE_NAME_GIVER = (  # a bond that no website named yet shows no website, so it is left alone
    "UPDATE bond_instrument SET field_sources = json_set(field_sources, '$.company_name', :source),"
    " field_days = json_set(coalesce(field_days, '{}'), '$.company_name', :day) WHERE issuer_company_id = :company"
    " AND coalesce(json_extract(field_sources, '$.company_name'), json_extract(field_sources, '$.all')) IS NOT NULL"
)
TABLES_OF_A_BOND = {
    "source_snapshot": "DELETE FROM source_snapshot WHERE bond_instrument_id = ?",
    "instrument_change": "DELETE FROM instrument_change WHERE bond_instrument_id = ?",
    "instrument_rating": "DELETE FROM instrument_rating WHERE bond_instrument_id = ?",
}

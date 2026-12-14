// Create the text parameter ExportFolder, ending in a folder separator.
// Create one blank query named RetainIQ and paste this query into Advanced Editor.
// Load separate queries using = RetainIQ[DimCustomer], etc. Disable load on RetainIQ.
let
    Read = (name as text, types as list) as table =>
        let
            Csv = Csv.Document(File.Contents(ExportFolder & name & ".csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
            Headers = Table.PromoteHeaders(Csv, [PromoteAllScalars=true]),
            EmptyAsNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers))
        in Table.TransformColumnTypes(EmptyAsNull, types, "en-US"),
    Key = {{"customer_ref", type text}},
    Profiles = Read("customer_profiles", Key & {{"tenure_months", Int64.Type}, {"contract", type text}}),
    Segments = Read("customer_segments", Key & {{"segment_id", type text}}),
    Charges = Read("customer_financials", Key & {{"monthly_charges", Currency.Type}, {"total_charges", Currency.Type}, {"charge_percentile", type number}, {"value_tier", type text}}),
    Scores = Read("benchmark_predictions", Key & {{"model_version", type text}, {"propensity", type number}, {"risk_category", type text}, {"observed_churn", type logical}}),
    Exposure = Read("financial_exposure", Key & {{"segment_id", type text}, {"exposure_proxy", type number}, {"quadrant", type text}}),
    Expand = (left as table, right as table, fields as list) as table =>
        Table.ExpandTableColumn(Table.NestedJoin(left, {"customer_ref"}, right, {"customer_ref"}, "joined", JoinKind.LeftOuter), "joined", fields),
    Customer = Expand(Expand(Expand(Expand(Profiles, Segments, {"segment_id"}), Scores, {"risk_category"}), Charges, {"value_tier"}), Exposure, {"quadrant"}),
    Scenario = Read("scenario_analysis", {
        {"selected", Int64.Type}, {"spent", Currency.Type}, {"net_benefit", type number}, {"roi", type number},
        {"budget", Currency.Type}, {"capacity", Int64.Type}, {"cost", Currency.Type}, {"effectiveness", type number},
        {"months", Int64.Type}, {"margin", type number}, {"monthly_discount", type number},
        {"monthly_survival", type number}, {"min_propensity", type number}, {"retained_proxy_only", type logical},
        {"budget_utilization", type number}
    }),
    Result = [
        DimCustomer = Customer,
        DimContract = Table.Distinct(Table.SelectColumns(Profiles, {"contract"})),
        DimSegment = Read("segment_dimension", {{"segment_id", type text}, {"segment_name", type text}}),
        DimRisk = Read("risk_dimension", {{"risk_category", type text}, {"ordinal", Int64.Type}}),
        DimModelVersion = Table.Distinct(Table.SelectColumns(Scores, {"model_version"})),
        FactPrediction = Scores,
        FactCustomerFinancial = Charges,
        FactFinancialExposure = Exposure,
        FactRetentionPriority = Read("retention_priorities", Key & {{"priority_rank", Int64.Type}, {"priority_score", type number}}),
        FactRetentionScenario = Table.AddIndexColumn(Scenario, "scenario_row", 1, 1, Int64.Type),
        AuditExecutive = Read("executive_metrics", {{"customers", Int64.Type}, {"charges_total", Currency.Type}, {"exposure_proxy", type number}})
    ]
in
    Result

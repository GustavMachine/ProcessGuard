let
    Source = Csv.Document(File.Contents(DataFolder & "/profiles.csv"), [Delimiter=",", Columns=3, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"review_rules", Int64.Type}, {"uncertain_rules", Int64.Type}, {"cases", Int64.Type}}, "en-US")
in
    Typed

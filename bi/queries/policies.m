let
    Source = Csv.Document(File.Contents(DataFolder & "/policies.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"policy", type text}, {"selected", Int64.Type}, {"pending", Int64.Type}, {"assumed_utility", Int64.Type}, {"review_cases", Int64.Type}, {"uncertain_cases", Int64.Type}}, "en-US")
in
    Typed

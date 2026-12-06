let
    Source = Csv.Document(File.Contents(DataFolder & "/summary.csv"), [Delimiter=",", Columns=2, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"metric", type text}, {"value", Int64.Type}}, "en-US")
in
    Typed

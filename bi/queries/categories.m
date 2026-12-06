let
    Source = Csv.Document(File.Contents(DataFolder & "/categories.csv"), [Delimiter=",", Columns=2, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"category", type text}, {"cases", Int64.Type}}, "en-US")
in
    Typed

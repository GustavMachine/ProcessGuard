-- Activity frequency (all events, including missing labels).
SELECT activity, COUNT(*) AS event_count FROM events GROUP BY activity ORDER BY event_count DESC;
-- Directly follows, based on source position, NOT inferred causality.
WITH sequence AS (
 SELECT activity, LEAD(activity) OVER (PARTITION BY trace_position ORDER BY event_position) AS next_activity,
 LEAD(event_position) OVER (PARTITION BY trace_position ORDER BY event_position) AS next_position
 FROM events
)
SELECT activity, next_activity, COUNT(*) AS transitions FROM sequence WHERE next_position IS NOT NULL GROUP BY activity,next_activity ORDER BY transitions DESC;
-- Trace size and repeated case IDs are not silently collapsed.
SELECT t.trace_position,t.case_id,COUNT(e.event_position) AS event_count FROM traces t LEFT JOIN events e USING(trace_position) GROUP BY t.trace_position,t.case_id;

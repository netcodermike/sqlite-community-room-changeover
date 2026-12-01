WITH ordered AS (
  SELECT room, booking_id, begins, ends,
         MAX(ends) OVER (
           PARTITION BY room ORDER BY begins, ends, booking_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
         ) AS previous_end
  FROM bookings
)
SELECT ordered.room, booking_id, begins, ends,
       begins - previous_end AS free_minutes,
       rooms.changeover_minutes,
       CASE
         WHEN previous_end IS NULL THEN 'first_booking'
         WHEN begins < previous_end THEN 'overlap'
         WHEN begins - previous_end < rooms.changeover_minutes THEN 'short_changeover'
         ELSE 'ready'
       END AS status
FROM ordered
JOIN rooms ON ordered.room = rooms.room
ORDER BY ordered.room, begins, ends, booking_id;

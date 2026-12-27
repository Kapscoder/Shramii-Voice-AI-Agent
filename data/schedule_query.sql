-- PostgreSQL demo: show the next day's active slots grouped by technician.
SELECT t.name AS technician, s.slot, c.name AS customer, v.problem, v.status
FROM final_schedule s JOIN technicians t USING (technician_id)
JOIN visits v USING (visit_id) JOIN customers c USING (customer_id)
WHERE s.visit_date = (CURRENT_DATE + 1)::text
ORDER BY t.name, s.slot;

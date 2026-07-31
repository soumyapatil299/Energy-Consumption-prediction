# TODO: Solved vs Resolved Alerts (week/month/year history)

- [ ] Update DB schema: `database_enhanced.sql`
  - Add `is_solved BOOLEAN DEFAULT FALSE`
  - Add `solved_at TIMESTAMP NULL`
  - Add indexes for `user_id,is_solved,solved_at` and `user_id,is_resolved,resolved_at`

- [ ] Update runtime DB init in `app.py` (`init_database()`)
  - Add the same columns to `anomalies` table (fallback with `ALTER TABLE` to avoid data loss)

- [ ] Backend logic in `app.py`
  - Add route `POST /alerts/<int:alert_id>/solve`
    - set `is_solved=TRUE`, `solved_at=NOW()`
  - Update `/alerts` route to support period selection (all/daily/weekly/monthly) for lists
    - split anomalies into:
      - Unresolved: `created_at in period AND is_solved=FALSE AND is_resolved=FALSE`
      - Solved: `solved_at in period AND is_solved=TRUE`
      - Resolved: `resolved_at in period AND is_resolved=TRUE`
  - Add history aggregation queries for week/month/year message counts.

- [ ] Frontend in `templates/alerts.html`
  - Add “Solve” button in Unresolved section
  - Add separate sections for Unresolved, Solved, Resolved
  - Add a message-history view for week/month/year

- [ ] Manual test
  - Create anomaly -> Unresolved appears
  - Click Solve -> moves to Solved
  - Click Resolve -> moves to Resolved
  - Verify week/month/year history shows correct counts

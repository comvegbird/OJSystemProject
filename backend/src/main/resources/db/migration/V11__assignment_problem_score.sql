ALTER TABLE assignment_problem
    ADD COLUMN score INT NOT NULL DEFAULT 10;

UPDATE assignment_problem ap
JOIN (
    SELECT assignment_id,
           problem_id,
           ROW_NUMBER() OVER (PARTITION BY assignment_id ORDER BY sort_order, problem_id) AS rn,
           COUNT(*) OVER (PARTITION BY assignment_id) AS cnt
    FROM assignment_problem
) ranked
  ON ap.assignment_id = ranked.assignment_id AND ap.problem_id = ranked.problem_id
SET ap.score = CASE
    WHEN ranked.cnt >= 100 THEN 1
    WHEN ranked.rn > ranked.cnt - MOD(100, ranked.cnt) THEN FLOOR(100 / ranked.cnt) + 1
    ELSE FLOOR(100 / ranked.cnt)
END;

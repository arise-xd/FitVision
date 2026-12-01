ALTER TABLE analysis_tasks ADD COLUMN tracked_side VARCHAR(10);
UPDATE analysis_tasks SET tracked_side = 'LEFT' WHERE tracked_side IS NULL;

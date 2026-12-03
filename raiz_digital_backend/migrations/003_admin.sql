ALTER TABLE produtores
ADD COLUMN IF NOT EXISTS is_admin BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_produtores_is_admin
ON produtores (is_admin)
WHERE is_admin = TRUE;

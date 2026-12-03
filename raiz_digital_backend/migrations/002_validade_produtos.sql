ALTER TABLE produtos
ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ;

-- Produtos existentes ganham sete dias completos a partir desta migração.
UPDATE produtos
SET updated_at = NOW()
WHERE updated_at IS NULL;

ALTER TABLE produtos
ALTER COLUMN updated_at SET DEFAULT NOW(),
ALTER COLUMN updated_at SET NOT NULL;

CREATE INDEX IF NOT EXISTS idx_produtos_updated_at
ON produtos (updated_at);

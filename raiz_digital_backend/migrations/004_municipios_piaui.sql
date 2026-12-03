ALTER TABLE produtores
ADD COLUMN IF NOT EXISTS cidade_ibge_id INTEGER,
ADD COLUMN IF NOT EXISTS uf CHAR(2) NOT NULL DEFAULT 'PI';

CREATE INDEX IF NOT EXISTS idx_produtores_cidade_ibge
ON produtores (cidade_ibge_id);

ALTER TABLE produtos
ADD COLUMN IF NOT EXISTS imagens_url TEXT[] NOT NULL DEFAULT '{}';

UPDATE produtos
SET imagens_url = ARRAY[imagem_url]
WHERE imagem_url IS NOT NULL
  AND imagem_url <> ''
  AND cardinality(imagens_url) = 0;

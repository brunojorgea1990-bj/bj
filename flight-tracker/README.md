# Flight tracker — Maldivas 10/07/2027

Acompanha passagens para MLE (Maldivas) saindo de GRU, GIG, BSB e SSA,
com conexão só em Londres, Istambul ou Dubai (mais trechos domésticos no Brasil).

- `config.json` — rota, data, aeroportos, hubs permitidos.
- `track.py` — faz a busca (via `google-flights-mcp`), grava em `prices.json` e informa quedas.
- `prices.json` — histórico de cada verificação.

Rodar: `python3 flight-tracker/track.py` (precisa de acesso a www.google.com e Node/npx).
Preços em R$ (BRL), 1 adulto, econômica, só ida.

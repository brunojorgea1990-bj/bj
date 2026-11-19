# Projeto Renovação Fit One

Objetivo: entender, pelos números, por que o aluno renova ou não renova o contrato.

## Regra de desfecho
- **Renovou**: fez o novo contrato até a data de vencimento.
- **Rematrícula**: voltou depois do vencimento.
- **Não voltou**: sem novo contrato.

## Como funciona (todo mês)
1. Levantar no OctaGym os contratos de prazo fixo que vencem no mês.
2. Para cada aluno, montar a ficha: check-ins na catraca, aulas coletivas, contatos registrados, plano, desconto e desfecho.
3. Rodar `python3 scripts/montar_dados.py` e atualizar o painel.

## Arquivos
- `dados/coorte_2026-11.csv`: contratos que vencem em novembro de 2026.
- `dados/fichas_2026-11.csv`: fichas dos contratos já vencidos (só o código do aluno, sem nome).
- `dados/a_vencer_2026-11.csv`: frequência dos alunos que ainda vão vencer.
- `scripts/montar_dados.py`: gera os arquivos do painel em `saida/` (contém primeiro nome do aluno; não versionar).
- `painel/index.html`: página do painel.

## Cuidados
- Catraca no OctaGym só a partir de out/2026; falha de registro de 13 a 17/11/2026.
- Contratos "ponte" da migração do Pacto, bolsas e cadastro de teste ficam fora.

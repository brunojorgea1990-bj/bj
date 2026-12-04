"""Monta os dados do painel de renovacao Fit One a partir das fichas levantadas no OctaGym.

Entradas: dados/fichas_2026-11.csv (contratos encerrados, com desfecho)
          dados/perfil_2026-11.csv (tempo de casa, idade, bairro, cadastro facial)
          dados/extras_2026-11.csv (familia na academia e uso de convenio, das notas e enderecos)
          dados/a_vencer_2026-11.csv (contratos que ainda vao vencer)
Saidas:   saida/contratos_encerrados.json e saida/a_vencer.json, no formato {rows, meta}.

Regras:
- Renovou = novo contrato feito ate a data de vencimento. Rematricula = voltou depois. Nao voltou = sem novo contrato.
- Frequencia = check-ins na catraca desde 01/10 / semanas entre 01/10 e o fim do contrato,
  limitado a 12/11 (a catraca quase nao registrou de 13 a 17/11).
- Planos Kids nao entram nas faixas de frequencia (crianca nem sempre passa na catraca).
"""
import csv, json, datetime as dt, pathlib

BASE = pathlib.Path(__file__).resolve().parent.parent
INICIO = dt.date(2026, 10, 1)
CORTE_CATRACA = dt.date(2026, 11, 12)
HOJE = dt.date(2026, 11, 19)
d = lambda s: dt.date.fromisoformat(s) if s else None

def freq_semana(checkins, fim):
    if checkins is None:
        return None
    fim_util = min(fim, CORTE_CATRACA)
    semanas = max((fim_util - INICIO).days / 7, 1)
    return round(checkins / semanas, 2)

def faixa(checkins, freq, kids):
    if kids:
        return "Kids (catraca não mede)"
    if checkins is None:
        return "Não levantado"
    if checkins == 0:
        return "Sem registro na catraca"
    if freq < 1.5:
        return "Menos de 1,5x por semana"
    if freq < 3:
        return "1,5 a 3x por semana"
    return "3x ou mais por semana"

def janela_contato(antec):
    if antec is None:
        return "Sem contato registrado"
    if antec >= 10:
        return "10 dias ou mais antes"
    if antec >= 4:
        return "4 a 9 dias antes"
    return "3 dias antes ou depois"

perfil = {r["member_id"]: r for r in csv.DictReader(open(BASE / "dados/perfil_2026-11.csv", encoding="utf-8"))}
extras = {r["member_id"]: r for r in csv.DictReader(open(BASE / "dados/extras_2026-11.csv", encoding="utf-8"))}

def faixa_casa(anos):
    return "Menos de 2 anos" if anos < 2 else ("2 a 5 anos" if anos < 5 else "5 anos ou mais")

def faixa_idade(anos):
    return "Menos de 30" if anos < 30 else ("30 a 44" if anos < 45 else ("45 a 59" if anos < 60 else "60 ou mais"))

def perfil_campos(mid, fim, kids):
    p, x = perfil[mid], extras.get(mid[:8], {})
    casa = (fim - d(p["desde"])).days / 365.25 if p["desde"] else None
    idade = (fim - d(p["nascimento"])).days / 365.25 if p["nascimento"] else None
    bairro = p["bairro"].title() if p["bairro"] in ("CRUZEIRO NOVO", "SETOR SUDOESTE") else "Outros bairros"
    return {
        "tempo_de_casa": faixa_casa(casa) if casa is not None else "Não informado",
        "faixa_idade": "Kids" if kids else (faixa_idade(idade) if idade is not None else "Não informado"),
        "bairro": bairro,
        "treina_com_familia": "Sim" if x.get("familia") == "S" else "Não",
        "migrou_para_convenio": "Sim" if x.get("treina_por_convenio_apos_vencer") == "S" else "Não",
        "rosto_cadastrado": ("Sim" if p["facial_cadastrado"] == "S" else "Não") if p["facial_cadastrado"] else "Não levantado",
    }

encerrados = []
for i, r in enumerate(csv.DictReader(open(BASE / "dados/fichas_2026-11.csv", encoding="utf-8")), 1):
    fim, kids = d(r["fim"]), "KIDS" in r["plano"]
    ck = int(r["checkins_desde_out"]) if r["checkins_desde_out"] else None
    fr = freq_semana(ck, fim)
    pc = d(r["primeiro_contato"])
    antec = (fim - pc).days if pc else None
    ult = d(r["ultimo_checkin"])
    encerrados.append({
        "contrato": f"C{i:02d}",
        "plano": r["plano"],
        "vencimento": r["fim"],
        "checkins": ck,
        "freq_semana": fr,
        "faixa_frequencia": faixa(ck, fr, kids),
        "ultimo_checkin": r["ultimo_checkin"] or None,
        "dias_sem_vir_no_vencimento": (fim - ult).days if ult else None,
        # fichas da rotina semanal podem vir sem aulas/contatos levantados: fica em branco, nao vira zero
        "aulas_coletivas": int(r["aulas_presente"]) if r["aulas_presente"] else None,
        "fez_coletiva": ("Sim" if int(r["aulas_presente"]) > 0 else "Não") if r["aulas_presente"] else ("Sim" if r["modalidades"] else "Não levantado"),
        "modalidades": r["modalidades"].replace(";", ", ") or None,
        "contatos_registrados": int(r["notas_contato"]) + int(r["ligacoes"]) if r["notas_contato"] else None,
        "primeiro_contato": r["primeiro_contato"] or None,
        "dias_antes_do_vencimento": antec,
        "janela_contato": janela_contato(antec),
        "desfecho": {"renovou": "Renovou no prazo", "rematricula": "Rematrícula", "nao_voltou": "Não voltou", "em_aberto": "Em aberto"}[r["desfecho"]],
        "novo_contrato_em": r["data_novo_contrato"] or None,
        "observacao": r["obs"],
        **perfil_campos(r["member_id"], fim, kids),
    })

NOMES = {
 "cfda116d":"Ana Beatriz B.","b960c80f":"Cristine F.","d01dd605":"Elaine R.","91a756ba":"Mariza R.","b1216fc4":"Eva S.",
 "5895b663":"Marcus C.","c0950876":"Leonice P.","81552e93":"Thaiane S.","0f3ef8e1":"Mariana C.","fa712819":"Sara B.",
 "e05b37bc":"Sandra T.","b5c430ff":"Nayara S.","19a1785a":"Joana C.","4b49940e":"Patricia B.","78eb3697":"Livia S.",
 "67031f75":"Sara A.","b51df97a":"Edmilson S.","6625a72c":"Gustavo V.","d17707d8":"Gabriela D.","cbb2478e":"Fabio S.",
 "078d9c72":"Reinaldo O.","9f43036e":"Márcia S.","17bd94e6":"Wellington F.","d5a334ad":"Leila D.","72177ca9":"Ediná O.",
 "a17115b5":"Amadeu C.","b6d1dd12":"Andrey D.","c49a93ce":"Leandro M.","0aa2e263":"Gabriel S.","16edbe81":"José Guilherme C.",
 "51ceffca":"Ciro L.","c8bd277b":"Laura S.",
}
ORDEM = {"Alto": 0, "Médio": 1, "Kids": 2, "Baixo": 3}
a_vencer = []
for r in csv.DictReader(open(BASE / "dados/a_vencer_2026-11.csv", encoding="utf-8")):
    fim, kids = d(r["fim"]), "KIDS" in r["plano"]
    ck = int(r["checkins_desde_out"]); ult = d(r["ultimo_checkin"])
    fr = freq_semana(ck, fim)
    if kids:
        risco, acao = "Kids", "Falar com o responsável e o professor da turma sobre a evolução da criança e renovar antes do vencimento"
    elif ck == 0 or (ult and ult < dt.date(2026, 10, 29)):
        risco, acao = "Alto", "Professor e consultor ligam hoje: entender o motivo do sumiço antes de falar de preço"
    elif fr < 1.5:
        risco, acao = "Médio", "Consultor chama hoje com a condição de renovação e convida para uma aula coletiva"
    else:
        risco, acao = "Baixo", "Consultor fecha a renovação antes do vencimento para não virar rematrícula"
    a_vencer.append({
        "aluno": NOMES[r["member_id"][:8]],
        "plano": r["plano"],
        "vencimento": r["fim"],
        "dias_para_vencer": (fim - HOJE).days,
        "consultor": r["consultor"],
        "checkins": ck,
        "freq_semana": fr,
        "ultimo_checkin": r["ultimo_checkin"] or None,
        "risco": risco,
        "acao_sugerida": acao,
    })
a_vencer.sort(key=lambda x: (ORDEM[x["risco"]], x["vencimento"]))

codigo = pathlib.Path(__file__).read_text(encoding="utf-8")
meta = lambda entrada: [
    {"label": "montar_dados.py", "value": codigo, "type": "code", "lang": "python"},
    {"label": "Entrada", "value": entrada},
    {"label": "Levantado no OctaGym em", "value": "18 e 19/11/2026 (linha do tempo, catraca e contratos de cada aluno)"},
]
(BASE / "saida").mkdir(exist_ok=True)
json.dump({"rows": encerrados, "meta": meta("dados/fichas_2026-11.csv")}, open(BASE / "saida/contratos_encerrados.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({"rows": a_vencer, "meta": meta("dados/a_vencer_2026-11.csv")}, open(BASE / "saida/a_vencer.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(encerrados), len(a_vencer))

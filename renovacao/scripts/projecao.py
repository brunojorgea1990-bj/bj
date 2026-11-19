"""Projecao de renovacao Fit One: chance de renovar, perfil, dono e acao para cada aluno que vence nos proximos 4 meses.

Entradas (pasta privado/, fora do git, exportadas do OctaGym):
  vencer_p*.json  -> list_members com contrato vencendo na janela (ultima ida, entrada, nascimento, endereco, plano)
  exp_p*.json     -> list_expiring_memberships (consultor e professor responsaveis, vencimento e preco)
  risco_*.json    -> list_at_risk_members (check-ins em 14 dias, tendencia, risco de pagamento, NPS)
Saida: saida/projecao.json no formato {rows, meta} para o painel.

A nota e uma regra simples calibrada no piloto de novembro/2026 (34 contratos):
- quem nao aparece na catraca ha semanas quase nunca renova; quem vem 1,5x/semana ou mais quase sempre volta;
- contato 10+ dias antes do vencimento evita que a renovacao vire rematricula;
- familia, 60+ e tempo de casa longo pesam a favor. Os pesos sao revistos todo mes com os novos desfechos.
"""
import glob, json, pathlib, datetime as dt
from collections import defaultdict

BASE = pathlib.Path(__file__).resolve().parent.parent
HOJE = dt.date.today()
# A catraca falhou de 13 a 17/11/2026: ate os dados voltarem ao normal, conta a ultima ida a partir de 12/11.
CORTE_CATRACA = min(HOJE, dt.date(2026, 11, 12)) if HOJE < dt.date(2026, 11, 26) else HOJE
TECNICA, COMERCIAL = "Luisa (coord. técnica)", "Maria Luiza (coord. comercial)"

def carrega(padrao, chave):
    out = []
    for f in sorted(glob.glob(str(BASE / "privado" / padrao))):
        out += json.load(open(f, encoding="utf-8"))[chave]
    return out

vencer = {m["id"]: m for m in carrega("vencer_p*.json", "members")}
exp = {m["member_profile_id"]: m for m in carrega("exp_p*.json", "memberships")}
risco = {m["member_profile_id"]: m for m in carrega("risco_*.json", "members")}
d = lambda s: dt.date.fromisoformat(s[:10]) if s else None

# familia: mesmo CEP e mesmo ultimo sobrenome entre os alunos da janela
chave_fam = defaultdict(list)
for mid, m in vencer.items():
    c = m["client"]
    sobrenome = (c.get("full_name") or "").strip().split(" ")[-1].upper()
    if c.get("address_zip_code") and sobrenome:
        chave_fam[(c["address_zip_code"], sobrenome)].append(mid)
familia = {mid for v in chave_fam.values() if len(v) > 1 for mid in v}

MSG = {
 "Sumido": ("Oi, {nome}! Aqui é {prof}, do treino da Fit One. Senti sua falta nas últimas semanas. "
            "Aconteceu alguma coisa com a rotina? Se quiser, monto um treino mais curto que caiba no seu horário. "
            "Qual dia desta semana fica melhor pra você passar aqui?"),
 "Esfriando": ("Oi, {nome}! {prof} aqui da Fit One. Vi que você diminuiu o ritmo nas últimas semanas. "
               "Quer que eu ajuste seu treino ou te indique uma aula coletiva no seu horário? Me fala o que está pegando que a gente resolve junto."),
 "Novo em risco": ("Oi, {nome}! {prof} da Fit One aqui. Os primeiros meses são os mais importantes pra criar o hábito. "
                   "Bora marcar 20 minutos pra revisar seu treino e montar sua semana ideal? Qual horário você costuma vir?"),
 "Família": ("Oi, {nome}! Aqui é {cons}, da Fit One. Os planos de vocês vencem perto um do outro. "
             "Que tal resolvermos a renovação de todos de uma vez, numa passada só? Qual dia e horário ficam bons?"),
 "Sênior 60+": ("Olá, {nome}! Aqui é {cons}, da Fit One. É muito bom ver você treinando com a gente com tanta constância. "
                "Seu plano vence dia {venc}. Posso deixar sua renovação pronta para você não ter nenhuma pausa? Te explico as opções quando preferir, por aqui ou na recepção."),
 "Fiel": ("Oi, {nome}! Aqui é {cons}, da Fit One. Você está mandando bem, com uma frequência ótima 💪 "
          "Seu plano vence dia {venc}. Quer que eu já deixe sua renovação pronta, pra não ter pausa nos treinos? Te mando as opções hoje?"),
 "Kids": ("Olá! Aqui é {cons}, da Fit One. O plano de {nome} vence dia {venc}. "
          "Posso pedir ao professor da turma um retorno rápido da evolução e já deixar a renovação encaminhada? Qual o melhor horário pra conversarmos?"),
}

def primeiro_nome(nome):
    p = [x for x in (nome or "").replace(".", " ").split() if x]
    if not p:
        return "Aluno"
    ini = (p[-1][0].upper() + ".") if len(p) > 1 else ""
    return f"{p[0].capitalize()} {ini}".strip()

rows = []
for mid, m in vencer.items():
    e, r, c = exp.get(mid, {}), risco.get(mid, {}), m["client"]
    fim = d(e.get("end_date") or m.get("active_end_date"))
    if not fim:
        continue
    plano = (e.get("plan") or {}).get("name") or m.get("active_plan_name") or ""
    kids = "KIDS" in plano.upper()
    ass = {a["role_key"]: a["assignee_name"] for a in (e.get("member") or {}).get("assignments", [])}
    consultor = (lambda n: n[0].title() + (" " + n[-1][0].upper() + "." if len(n) > 1 else ""))(ass["consultor"].split()) if ass.get("consultor") else "Sem consultor"
    professor = ass.get("professor")
    professor = professor.split(" ")[0].title() if professor and professor.upper() != "CONSULTORIA" else None
    ult = d(m.get("last_checkin_at"))
    dias_sem = (CORTE_CATRACA - ult).days if ult else None
    entrada = d(m.get("joined_at"))
    casa = (fim - entrada).days / 365.25 if entrada else None
    nasc = d(c.get("birth_date"))
    idade = (HOJE - nasc).days / 365.25 if nasc else None
    fr = (r.get("factors") or {}).get("frequency") or {}
    ck14, trend = fr.get("checkins_14d"), r.get("frequency_trend")
    fam = mid in familia

    # chance de renovar
    if kids:
        p = 0.5
    elif dias_sem is None:
        p = 0.05
    elif dias_sem > 28:
        p = 0.15
    elif dias_sem > 14:
        p = 0.35
    elif dias_sem > 7:
        p = 0.55
    else:
        p = 0.75
    if not kids:
        if ck14 is not None and ck14 >= 4: p += 0.08
        if trend is not None and trend < 0.5: p -= 0.10
        if casa is not None and casa >= 5: p += 0.05
        if casa is not None and casa < 2 and (dias_sem is None or dias_sem > 14): p -= 0.05
        if idade is not None and idade >= 60: p += 0.05
    if fam: p += 0.05
    if r.get("payment_risk_tier") in ("high", "critical"): p -= 0.10
    if r.get("nps_last_score") is not None and r["nps_last_score"] <= 6: p -= 0.10
    p = max(0.02, min(0.95, p))

    # perfil e dono
    if kids:
        perfil = "Kids"
    elif dias_sem is None or dias_sem > 14:
        perfil = "Sumido"
    elif trend is not None and trend < 0.5 and (ck14 or 0) <= 2:
        perfil = "Esfriando"
    elif casa is not None and casa < 1 and (ck14 or 0) < 3:
        perfil = "Novo em risco"
    elif fam:
        perfil = "Família"
    elif idade is not None and idade >= 60:
        perfil = "Sênior 60+"
    else:
        perfil = "Fiel"
    dono = TECNICA if perfil in ("Sumido", "Esfriando", "Novo em risco") else COMERCIAL

    dias_venc = (fim - HOJE).days
    if perfil in ("Sumido", "Esfriando", "Novo em risco"):
        if dias_venc > 15:
            acao = "Professor recupera o aluno: contato pessoal, ajuste de treino ou aula coletiva. Ainda sem falar de preço."
        else:
            acao = "Professor e consultor juntos: entender o motivo e, se o aluno voltar a vir, fechar a renovação até o vencimento."
    elif perfil == "Kids":
        acao = "Professor manda um retorno da evolução da criança; consultor fecha com o responsável."
    else:
        if dias_venc > 30:
            acao = "Manter: reconhecer a constância. Contato de renovação começa 15 dias antes."
        elif dias_venc > 15:
            acao = "Preparar: confirmar plano e condição da tabela; agendar o contato de 15 dias antes."
        else:
            acao = "Fechar agora: primeiro contato hoje, com data e hora para assinar. Não deixar passar do vencimento."
    if dias_venc <= 15:
        fase = "Fechar (até 15 dias)"
    elif dias_venc <= 60:
        fase = "Preparar (16 a 60 dias)"
    else:
        fase = "Cuidar (61 a 120 dias)"

    nome = primeiro_nome(c.get("full_name"))
    msg = MSG[perfil].format(nome=nome.split(" ")[0], prof=professor or "o professor", cons=consultor if consultor != "Sem consultor" else "a equipe",
                             venc=fim.strftime("%d/%m"))
    rows.append({
        "aluno": nome, "plano": plano, "vencimento": fim.isoformat(), "mes_vencimento": fim.strftime("%Y-%m"),
        "dias_para_vencer": dias_venc, "fase": fase,
        "chance_renovar": round(p * 100), "faixa_chance": "Alta" if p >= 0.65 else ("Média" if p >= 0.35 else "Baixa"),
        "perfil": perfil, "dono": dono, "consultor": consultor, "professor": professor or "Sem professor definido",
        "dias_sem_vir": dias_sem, "checkins_14d": ck14,
        "tempo_de_casa_anos": round(casa, 1) if casa is not None else None,
        "familia_na_academia": "Sim" if fam else "Não",
        "mensalidade": round((e.get("price_cents") or 0) / 100, 2),
        "acao": acao, "mensagem_sugerida": msg,
    })

ordem = {"Fechar (até 15 dias)": 0, "Preparar (16 a 60 dias)": 1, "Cuidar (61 a 120 dias)": 2}
rows.sort(key=lambda x: (ordem[x["fase"]], x["chance_renovar"], x["vencimento"]))
codigo = pathlib.Path(__file__).read_text(encoding="utf-8")
meta = [{"label": "projecao.py", "value": codigo, "type": "code", "lang": "python"},
        {"label": "Calculado em", "value": HOJE.isoformat()},
        {"label": "Fonte", "value": "OctaGym: alunos com contrato vencendo nos próximos 120 dias, responsáveis e sinais de risco"}]
(BASE / "saida").mkdir(exist_ok=True)
json.dump({"rows": rows, "meta": meta}, open(BASE / "saida/projecao.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(rows))

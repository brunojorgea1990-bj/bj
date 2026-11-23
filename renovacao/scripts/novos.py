"""Perfil dos alunos novos da Fit One (cadastrados desde 01/09/2026, com contrato vigente).

Entrada: privado/novos_p*.json (list_members do OctaGym). Saida: saida/novos.json com contagens agregadas, sem nomes.
A pesquisa de perfil (como chegou, onde treinava) vem agregada de get_onboarding_survey_metrics e foi copiada abaixo.
"""
import glob, json, pathlib, datetime as dt
from collections import Counter

BASE = pathlib.Path(__file__).resolve().parent.parent
HOJE = dt.date.today()
FALHA_INI, FALHA_DIAS = dt.date(2026, 11, 13), 5  # catraca sem registro de 13 a 17/11/2026
N = []
for f in sorted(glob.glob(str(BASE / "privado/novos_p*.json"))):
    N += json.load(open(f, encoding="utf-8"))["members"]

def faixa_idade(b):
    a = (HOJE - dt.date.fromisoformat(b)).days / 365.25
    return "Menos de 18" if a < 18 else "18 a 24" if a < 25 else "25 a 34" if a < 35 else "35 a 44" if a < 45 else "45 a 54" if a < 55 else "55 a 64" if a < 65 else "65 ou mais"

def tipo_plano(p):
    p = (p or "").upper()
    return "Kids" if "KIDS" in p else "Hidro" if "HIDRO" in p else "Prime" if "PRIME" in p else "Student" if "STUDENT" in p else "Enjoy (musculação e ginástica)"

def comportamento(m):
    j = dt.date.fromisoformat(m["joined_at"][:10])
    if (HOJE - j).days < 14:
        return "Entrou há menos de 14 dias"
    u = m.get("last_checkin_at")
    if not u:
        return "Nunca passou na catraca"
    ult = dt.date.fromisoformat(u[:10])
    ds = (HOJE - ult).days - (FALHA_DIAS if ult < FALHA_INI else 0)
    return "Ativo (veio na última semana)" if ds <= 7 else ("Esfriando (8 a 14 dias sem vir)" if ds <= 14 else "Sumiu (mais de 14 dias sem vir)")

def duracao(m):
    # pela data de inicio e fim do contrato: o nome do plano nem sempre diz a duracao (ENJOY 4.0 sem sufixo tambem e de 18 meses)
    am = m.get("active_membership") or {}
    ini, fim = am.get("start_date"), m.get("active_end_date") or am.get("end_date")
    if "DIÁRIA" in (m.get("active_plan_name") or "").upper() or "CORTESIA" in (m.get("active_plan_name") or "").upper():
        return "Diária ou cortesia"
    if not ini or not fim:
        return "Não informado"
    meses = round((dt.date.fromisoformat(fim) - dt.date.fromisoformat(ini)).days / 30.44)
    return "18 meses" if meses >= 17 else ("12 meses" if meses >= 11 else "Até 3 meses")

bairros_perto = {"CRUZEIRO NOVO", "CRUZEIRO VELHO", "ÁREA OCTOGONAL", "SETOR SUDOESTE"}
dims = {
    "Faixa de idade": Counter(faixa_idade(m["client"]["birth_date"]) for m in N if m["client"].get("birth_date")),
    "Sexo": Counter({"female": "Mulheres", "male": "Homens"}.get(m["client"].get("gender"), "Não informado") for m in N),
    "Bairro": Counter((m["client"].get("address_neighborhood") or "Não informado").title() if (m["client"].get("address_neighborhood") or "").upper() in bairros_perto else "Outros bairros" for m in N),
    "Tipo de plano": Counter(tipo_plano(m.get("active_plan_name")) for m in N),
    "Duração do contrato": Counter(duracao(m) for m in N),
    "Primeiras semanas": Counter(comportamento(m) for m in N),
    "Mês de entrada": Counter(m["joined_at"][:7] for m in N),
}
# Pesquisa de perfil do onboarding (34 respostas de 234 enviadas), get_onboarding_survey_metrics em 19/11/2026
dims["Como chegou (pesquisa)"] = Counter({"Passando em frente": 12, "Indicação de amigo/familiar": 12, "Outro": 6, "Google / busca": 2, "Instagram": 2})
dims["Onde treinava antes (pesquisa)"] = Counter({"Smart Fit": 7, "Já era Fit One": 4, "Live 3.3": 3, "Bluefit": 1, "Academia do prédio": 1, "Estúdio / personal": 1, "Nadart": 1, "Ao ar livre": 1})
dims["Objetivo (pesquisa)"] = Counter({"Ganho de massa muscular": 25, "Saúde e qualidade de vida": 24, "Emagrecimento": 18, "Condicionamento físico": 18, "Aliviar o estresse": 11, "Performance": 4})

rows = []
for dim, c in dims.items():
    tot = sum(c.values())
    for g, n in c.most_common():
        rows.append({"dimensao": dim, "grupo": g, "alunos": n, "pct": round(100 * n / tot)})
codigo = pathlib.Path(__file__).read_text(encoding="utf-8")
meta = [{"label": "novos.py", "value": codigo, "type": "code", "lang": "python"},
        {"label": "Alunos novos analisados", "value": str(len(N))},
        {"label": "Calculado em", "value": HOJE.isoformat()}]
json.dump({"rows": rows, "meta": meta}, open(BASE / "saida/novos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(N), len(rows))

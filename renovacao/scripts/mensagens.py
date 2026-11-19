"""Sequencias de mensagens da Fit One por perfil de aluno.

Conceito: falar do aluno, nao do plano. Cada toque usa um detalhe real (aula, horario, tempo de casa),
oferece algo antes de pedir, faz uma pergunta so e nunca promete nada fora da tabela ou do contrato.
A tecnica fala de treino; a comercial fala de continuidade. Preco so quando o aluno pergunta.
"""

def _aula(c):
    if c.get("aula") and c.get("horario"):
        return f"{c['aula']} das {c['horario']}"
    if c.get("aula"):
        return c["aula"]
    return None

FEMININAS = ("Hidro", "Ginástica", "Natação")

def _treino(c):
    a = _aula(c)
    if a:
        return ("na " if a.startswith(FEMININAS) else "no ") + a
    if c.get("periodo"):
        return f"no seu treino da {c['periodo']}"
    return "nos treinos"

def _casa(c):
    anos = c.get("anos_casa")
    if anos is not None and anos >= 3:
        return f"São {int(anos)} anos de Fit One, "
    return ""

def _quem_tecnica(c):
    return f"Aqui é {c['prof']}, do treino." if c.get("prof") else "Aqui é da equipe de professores da Fit One."

def _quem_comercial(c):
    return f"Aqui é {c['cons']}, da Fit One." if c.get("cons") else "Aqui é da equipe da Fit One."

def _comercial(perfil, c):
    """Toques comerciais: reconhecimento antes, convite 15 dias antes, lembrete 7 dias antes, ultimo dia.
    Perto do vencimento, reconhecimento e convite vao juntos numa mensagem curta."""
    n, t, venc, dv = c["nome"], _treino(c), c["venc"], c["dias_venc"]
    quem = _quem_comercial(c)
    anos = c.get("anos_casa")
    oi = "Olá!" if perfil == "Kids" else (f"Olá, {n}!" if perfil == "Sênior 60+" else f"Oi, {n}!")
    if perfil == "Kids":
        recon = f"Pedi ao professor da turma de {n} um retorno de como ele(a) está evoluindo. Te mando assim que ele responder 🙂"
        recon_curto = f"O professor da turma de {n} vai me passar um retorno da evolução dele(a) 🙂"
        convite = f"O plano de {n} vence dia {venc}. Posso deixar a renovação pronta pra não ter pausa nas aulas? Qual o melhor horário pra conversarmos?"
        lembrete = f"Passando pra lembrar que o plano de {n} fecha dia {venc}. Deixo tudo pronto pra ele(a) seguir na mesma turma?"
        dia = f"Hoje é o último dia do plano de {n}. Consigo deixar tudo certo agora pra ele(a) continuar na mesma turma. Posso seguir?"
    elif perfil == "Família":
        recon = "Que bom ver a família treinando junta 🙂 Qualquer coisa que vocês precisarem, é só me chamar."
        recon_curto = "Que bom ver a família treinando junta 🙂"
        convite = f"Os planos de vocês vencem perto um do outro (o seu fecha dia {venc}). Pra ninguém precisar vir duas vezes, deixo a renovação de todos pronta junto? Qual dia é melhor pra vocês?"
        lembrete = f"Os planos de vocês fecham dia {venc}. Deixo tudo pronto na recepção pra vocês só confirmarem?"
        dia = "Hoje é o último dia dos planos de vocês. Consigo deixar tudo certo agora pra ninguém parar. Posso seguir?"
    elif perfil == "Sênior 60+":
        base = f"é muito bonito ver sua constância {t}"
        recon = (f"São {int(anos)} anos de Fit One, e {base}. Obrigado por fazer parte da nossa história!" if anos and anos >= 3
                 else f"{base[0].upper()}{base[1:]}. Obrigado por treinar com a gente!")
        recon_curto = recon.split(". ")[0] + "."
        convite = f"Seu plano vence dia {venc}. Posso cuidar da sua renovação por aqui mesmo, ou prefere que eu explique pessoalmente na recepção no seu próximo treino?"
        lembrete = f"Seu plano fecha dia {venc}. Deixo tudo pronto pra você não ter nenhuma pausa? É só me confirmar."
        dia = "Hoje é o último dia do seu plano. Deixo tudo pronto agora pra você seguir treinando normalmente amanhã?"
    else:
        recon = f"Passando só pra dizer que dá gosto ver sua constância {t} 🔥 Se precisar de algo, tô por aqui."
        recon_curto = f"Dá gosto ver sua constância {t} 🔥"
        convite = f"Seu plano fecha dia {venc} e quero garantir que você não fique nenhum dia parado(a). Prefere que eu deixe tudo pronto pra você só confirmar, ou quer passar aqui pra conversarmos?"
        lembrete = f"Faltam poucos dias pro seu plano fechar ({venc}). Deixo sua renovação pronta pra não ter pausa? É só me dar um ok."
        dia = "Hoje é o último dia do seu plano. Deixo tudo pronto agora pra você treinar normalmente amanhã? É só me confirmar."
    if dv > 15:
        return (["Agora (só relacionamento)", "15 dias antes do vencimento", "7 dias antes do vencimento"],
                [f"{oi} {quem} {recon}", f"{oi} {convite}", f"{oi} {lembrete}"])
    if dv > 7:
        return (["Hoje", "7 dias antes do vencimento", "No dia do vencimento"],
                [f"{oi} {quem} {recon_curto} {convite}", f"{oi} {lembrete}", f"{oi} {dia}"])
    return (["Hoje", "Em 2 dias, se não responder", "No dia do vencimento"],
            [f"{oi} {quem} {recon_curto} {convite}", f"{oi} {lembrete}", f"{oi} {dia}"])

def sequencia(perfil, c):
    n = c["nome"]
    t = _treino(c)
    venc = c["venc"]
    if perfil == "Sumido":
        q = ["Hoje", "Em 3 dias, se não responder", "Em 7 dias, se ainda não voltou"]
        tx = [
            f"Oi, {n}! {_quem_tecnica(c)} Faz umas semanas que não te vejo {t}. Tá tudo bem por aí? 🙂",
            f"{n}, pensei num treino mais curto, uns 35 minutos só com o essencial, pra caber nessa fase mais corrida. Quer que eu monte pra você? Qual dia da semana fica mais fácil vir?",
            f"{n}, separei 3 exercícios simples pra fazer em casa enquanto a rotina não deixa vir. Te mando? E quando der pra voltar, seu treino tá aqui te esperando 💪",
        ]
    elif perfil == "Esfriando":
        q = ["Hoje", "Em 3 dias, se não responder", "Na próxima vez que vier à academia"]
        tx = [
            f"Oi, {n}! {_quem_tecnica(c)} Notei que suas idas diminuíram nas últimas semanas. Foi a rotina ou o treino ficou repetitivo?",
            f"{n}, se o treino tá cansando, eu renovo ele essa semana com coisas novas. Se for horário, te indico uma aula que encaixe. O que te ajuda mais agora?",
            f"Conversa ao vivo: o professor procura {n} no salão, pergunta como está e mostra o ajuste no treino. Registrar a conversa na ficha.",
        ]
    elif perfil == "Novo em risco":
        q = ["Hoje", "Em 3 dias", "Em 15 dias"]
        tx = [
            f"Oi, {n}! {_quem_tecnica(c)} Os primeiros meses são os que fazem o hábito pegar. Bora fechar os seus dias fixos da semana? Quais horários você consegue vir?",
            f"{n}, montei uma sugestão de semana pra você começar: 3 dias de treino e uma aula coletiva pra variar. Quer que eu te mostre na próxima vez que vier?",
            f"{n}, já são algumas semanas de Fit One! Como você tá se sentindo? Se quiser, marcamos uma reavaliação pra ver sua evolução.",
        ]
    else:
        q, tx = _comercial(perfil, c)
    return [{"quando": a, "texto": b} for a, b in zip(q, tx)]


OBJECOES = [
    ("Tá caro / vou ver o preço", "Entendo. Posso te mostrar quanto fica por treino com a sua frequência? Às vezes a conta muda bastante. E te passo a condição da tabela, sem pegadinha."),
    ("Estou sem tempo", "Faz sentido, a rotina aperta mesmo. Que tal um treino de 35 a 40 minutos, só o essencial? Dá pra manter o ritmo sem perder o que você já conquistou."),
    ("Vou pensar", "Claro! Pra te ajudar a pensar: o que pesa mais pra você hoje, horário, valor ou o treino em si? Assim eu te mando só o que interessa."),
    ("Vou me mudar / mudei de bairro", "Poxa, vamos sentir sua falta! Se ainda passar pela região no trabalho, posso ver um horário que encaixe. E se não der, fica a porta aberta pra quando voltar."),
    ("Problema de saúde / lesão", "Primeiro sua saúde. Quando tiver liberação médica, o professor monta um treino adaptado. Quer que eu deixe isso combinado com ele?"),
    ("Vou treinar pelo Wellhub / TotalPass", "Tranquilo, você continua sendo bem-vindo(a) aqui. Só te conto o que muda no plano: professor responsável, aulas com reserva e avaliação. Quer comparar rapidinho?"),
]

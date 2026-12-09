"""Gera um bloco DADOS 100% FICTÍCIO, com a mesma estrutura das abas da planilha.
Uso: python3 gerar_dados.py > dados.json
"""
import json, sys, calendar
from datetime import date

FECH, FECH_FEV, VENC = 29, 28, 8

def venc_fatura(d: date) -> date:
    fech = FECH_FEV if d.month == 2 else FECH
    add = 1 if d.day <= fech else 2
    m = d.month - 1 + add
    return date(d.year + m // 12, m % 12 + 1, VENC)

def add_meses(d: date, n: int) -> date:
    m = d.month - 1 + n
    y = d.year + m // 12
    m = m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))

def br(d): return d.strftime("%d/%m/%Y")

L = []
def lanc(data, desc, valor, cat, sub, nat="", sinal="+", cartao="", parcela="", total="", venc=None, origem="Manual", obs=""):
    d = date.fromisoformat(data) if isinstance(data, str) else data
    if cat == "Cartão" and venc is None:
        venc = venc_fatura(d)
    L.append({
        "id": len(L) + 1, "data": br(d), "descricao": desc, "valor": round(valor, 2), "sinal": sinal,
        "categoria": cat, "subcategoria": sub, "natureza": nat, "cartao": cartao,
        "parcela": parcela, "totalParcelas": total,
        "vencimentoFatura": br(venc) if venc else "", "registradoEm": br(d),
        "origem": origem, "observacao": obs,
        "valorAssinado": round(valor * (-1 if sinal == "-" else 1), 2),
    })

fixos = [
    {"descricao": "Salário base", "valor": 6200, "valorVariavel": "Não", "tolerancia": 0, "categoria": "Entrada", "subcategoria": "Salário", "natureza": "Fixa", "diaCobranca": 5, "cartao": "", "inicio": "05/01/2026", "fim": "", "ativo": "Sim"},
    {"descricao": "Financiamento imóvel", "valor": 1500, "valorVariavel": "Sim", "tolerancia": 2, "categoria": "Saída", "subcategoria": "Moradia", "natureza": "Fixa", "diaCobranca": 5, "cartao": "", "inicio": "05/11/2026", "fim": "", "ativo": "Sim"},
    {"descricao": "Condomínio", "valor": 380, "valorVariavel": "Sim", "tolerancia": 5, "categoria": "Saída", "subcategoria": "Moradia", "natureza": "Fixa", "diaCobranca": 10, "cartao": "", "inicio": "10/01/2026", "fim": "10/12/2026", "ativo": "Sim"},
    {"descricao": "Internet", "valor": 99.9, "valorVariavel": "Não", "tolerancia": 0, "categoria": "Saída", "subcategoria": "Contas", "natureza": "Fixa", "diaCobranca": 15, "cartao": "", "inicio": "15/01/2026", "fim": "", "ativo": "Sim"},
    {"descricao": "Energia", "valor": 180, "valorVariavel": "Sim", "tolerancia": 5, "categoria": "Saída", "subcategoria": "Contas", "natureza": "Fixa", "diaCobranca": 22, "cartao": "", "inicio": "22/01/2026", "fim": "", "ativo": "Sim"},
    {"descricao": "Streaming", "valor": 44.9, "valorVariavel": "Não", "tolerancia": 0, "categoria": "Cartão", "subcategoria": "Assinaturas", "natureza": "Fixa", "diaCobranca": 8, "cartao": "Caixa", "inicio": "08/01/2026", "fim": "", "ativo": "Sim"},
    {"descricao": "Academia", "valor": 149.9, "valorVariavel": "Não", "tolerancia": 0, "categoria": "Cartão", "subcategoria": "Saúde", "natureza": "Fixa", "diaCobranca": 8, "cartao": "Caixa", "inicio": "08/01/2026", "fim": "", "ativo": "Sim"},
    {"descricao": "Seguro auto", "valor": 310, "valorVariavel": "Não", "tolerancia": 0, "categoria": "Cartão", "subcategoria": "Encargos", "natureza": "Fixa", "diaCobranca": 8, "cartao": "Caixa", "inicio": "08/03/2026", "fim": "08/02/2027", "ativo": "Sim"},
    {"descricao": "Curso de idiomas", "valor": 260, "valorVariavel": "Não", "tolerancia": 0, "categoria": "Saída", "subcategoria": "Educação", "natureza": "Fixa", "diaCobranca": 12, "cartao": "", "inicio": "12/01/2026", "fim": "", "ativo": "Não"},
]

HOJE = date(2026, 10, 19)

# Fixos lançados (Origem Fixo) de jul a out
for mes in (7, 8, 9, 10):
    lanc(date(2026, mes, 5), "Salário base", 6200, "Entrada", "Salário", "Fixa", origem="Fixo")
    lanc(date(2026, mes, 10), "Condomínio", {7: 375, 8: 375, 9: 382, 10: 404}[mes], "Saída", "Moradia", "Fixa", origem="Fixo")
    lanc(date(2026, mes, 15), "Internet", 99.9, "Saída", "Contas", "Fixa", origem="Fixo")
    if date(2026, mes, 22) <= HOJE:
        lanc(date(2026, mes, 22), "Energia", {7: 171.4, 8: 188.2, 9: 176.9}[mes], "Saída", "Contas", "Fixa", origem="Fixo")
    # fixos de cartão: lançados com vencimento dia 8 do mês
    v = date(2026, mes, 8)
    lanc(date(2026, mes - 1, 9), "Streaming", 44.9, "Cartão", "Assinaturas", "Fixa", cartao="Caixa", venc=v, origem="Fixo")
    lanc(date(2026, mes - 1, 9), "Academia", 149.9, "Cartão", "Saúde", "Fixa", cartao="Caixa", venc=v, origem="Fixo")
    lanc(date(2026, mes - 1, 9), "Seguro auto", 310, "Cartão", "Encargos", "Fixa", cartao="Caixa", venc=v, origem="Fixo")
    if date(2026, mes, 7) <= HOJE:
        lanc(date(2026, mes, 7), "Envio reserva", {7: 1300, 8: 1150, 9: 1000, 10: 900}[mes], "Economia", "Reserva")

# Renda extra variável
lanc("2026-08-20", "Freela revisão", 900, "Entrada", "Renda extra", "Variável")
lanc("2026-10-03", "Venda bicicleta", 450, "Entrada", "Outros", "Variável")

# Diários
diarios = [
    ("2026-07-03", "Uber", 23.5, "Transporte"), ("2026-07-06", "Mercado", 214.3, "Comida"), ("2026-07-12", "Farmácia", 48.9, "Saúde"),
    ("2026-07-19", "Mercado", 189.7, "Comida"), ("2026-07-26", "Cinema", 56, "Lazer"), ("2026-07-29", "Padaria", 31.2, "Comida"),
    ("2026-08-02", "Mercado", 231.4, "Comida"), ("2026-08-09", "Combustível", 150, "Transporte"), ("2026-08-14", "Bar", 87.5, "Lazer"),
    ("2026-08-21", "Mercado", 176.2, "Comida"), ("2026-08-27", "Conserto geladeira", 320, "Extraordinário"),
    ("2026-09-04", "Mercado", 198.6, "Comida"), ("2026-09-10", "Combustível", 160, "Transporte"), ("2026-09-15", "Presente", 95, "Compras"),
    ("2026-09-22", "Mercado", 205.1, "Comida"), ("2026-09-28", "Farmácia", 62.4, "Saúde"),
    ("2026-10-02", "Mercado", 221.9, "Comida"), ("2026-10-08", "Combustível", 170, "Transporte"), ("2026-10-11", "Restaurante", 112.8, "Lazer"),
    ("2026-10-16", "Mercado", 187.3, "Comida"), ("2026-10-18", "Uber", 27.4, "Transporte"),
]
for d, desc, v, sub in diarios:
    lanc(d, desc, v, "Diário", sub)

# Cartão avulso
avulsos = [
    ("2026-06-05", "Livraria", 89.9, "Compras"), ("2026-06-18", "Delivery", 72.5, "Comida"), ("2026-06-26", "Posto", 180, "Transporte"),
    ("2026-07-04", "Delivery", 64.3, "Comida"), ("2026-07-15", "Roupa", 249.9, "Compras"), ("2026-07-27", "Posto", 190, "Transporte"),
    ("2026-07-30", "Show", 220, "Lazer"),  # depois do fechamento → vence 08/09
    ("2026-08-05", "Delivery", 81.7, "Comida"), ("2026-08-18", "Posto", 175, "Transporte"), ("2026-08-25", "Tênis", 389.9, "Compras"),
    ("2026-09-03", "Delivery", 58.4, "Comida"), ("2026-09-12", "Posto", 185, "Transporte"), ("2026-09-20", "Jantar", 168, "Lazer"),
    ("2026-09-30", "Delivery", 77.2, "Comida"),  # após 29/09 → 08/11
    ("2026-10-06", "Posto", 195, "Transporte"), ("2026-10-14", "Farmácia", 54.3, "Saúde"),
]
for d, desc, v, sub in avulsos:
    lanc(d, desc, v, "Cartão", sub, cartao="Caixa")
# Estorno (Sinal -) na mesma categoria
lanc("2026-08-28", "Estorno tênis (troca)", 389.9, "Cartão", "Compras", sinal="-", cartao="Caixa", obs="Devolução do tênis de 25/08")

# Parcelados: uma linha por parcela, Data = data real da compra
def parcelado(data, desc, total, n, sub):
    d = date.fromisoformat(data)
    v1 = venc_fatura(d)
    for i in range(n):
        lanc(d, desc, round(total / n, 2), "Cartão", sub, cartao="Caixa", parcela=i + 1, total=n, venc=add_meses(v1, i))

parcelado("2026-08-10", "Notebook", 2500, 10, "Compras")      # 08/09/2026 → 08/06/2027
parcelado("2026-09-30", "Geladeira", 1800, 6, "Compras")      # após fechamento → 08/11/2026 → 08/04/2027
parcelado("2026-07-12", "Passagem aérea", 900, 4, "Lazer")    # 08/08/2026 → 08/11/2026

dados = {
    "meta": {
        "planilha": "Finanças – Termômetro",
        "geradoEm": br(HOJE),
        "dataReferencia": br(HOJE),
        "observacao": "DADOS FICTÍCIOS DE TESTE — substituir pelo export da planilha",
    },
    "cartoes": [{"nome": "Caixa", "fechamento": 29, "fechamentoFevereiro": 28, "vencimento": 8}],
    "fixos": fixos,
    "lancamentos": L,
    "conciliacoes": [
        {"data": "30/06/2026", "tipo": "Saldo inicial", "referencia": "Conta corrente", "valorCalculado": "", "valorReal": 2350, "diferenca": "", "observacao": ""},
        {"data": "30/06/2026", "tipo": "Reserva inicial", "referencia": "Reserva", "valorCalculado": "", "valorReal": 8000, "diferenca": "", "observacao": ""},
        {"data": "30/09/2026", "tipo": "Conta", "referencia": "Conta corrente", "valorCalculado": "", "valorReal": 380, "diferenca": "", "observacao": "saldo conferido no app do banco"},
    ],
}
json.dump(dados, sys.stdout, ensure_ascii=False, indent=1)

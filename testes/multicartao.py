"""Variante dos dados de teste com 3 cartões (usada pelos testes de vários cartões)."""
import json, calendar
from datetime import date
def _venc(d, fech, fechfev, venc):
    fm = lambda m: fechfev if m == 2 else fech
    cm = 0 if d.day <= fm(d.month) else 1
    y, m = d.year + (d.month - 1 + cm) // 12, (d.month - 1 + cm) % 12 + 1
    add = cm + (0 if venc > fm(m) else 1)
    y2, m2 = d.year + (d.month - 1 + add) // 12, (d.month - 1 + add) % 12 + 1
    return date(y2, m2, venc)
def gera(base):
    d = json.loads(json.dumps(base))
    d["cartoes"] += [{"nome": "Raiô", "fechamento": 3, "fechamentoFevereiro": 3, "vencimento": 12},
                     {"nome": "Platinum", "fechamento": 20, "fechamentoFevereiro": 18, "vencimento": 28}]
    nid = 5000
    def compra(cartao, dia, desc, valor, regra, sub="Compras", parcela="", total="", venc=None):
        nonlocal nid; nid += 1
        v = venc or _venc(dia, *regra)
        d["lancamentos"].append({"id": nid, "data": dia.strftime("%d/%m/%Y"), "descricao": desc, "valor": valor, "sinal": "+", "categoria": "Cartão",
            "subcategoria": sub, "natureza": "", "cartao": cartao, "parcela": parcela, "totalParcelas": total, "vencimentoFatura": v.strftime("%d/%m/%Y"),
            "registradoEm": dia.strftime("%d/%m/%Y"), "origem": "Manual", "observacao": "", "valorAssinado": valor})
    R_, P_ = (3, 3, 12), (20, 18, 28)
    for dia, desc, v in [(date(2026, 7, 10), "Mercado online", 120.0), (date(2026, 8, 9), "Farmácia", 80.0), (date(2026, 9, 15), "Restaurante", 150.0),
                         (date(2026, 10, 2), "Delivery", 60.0), (date(2026, 10, 10), "Livraria", 95.0)]:
        compra("Raiô", dia, desc, v, R_)
    v1 = _venc(date(2026, 9, 20), *R_)
    for i in range(5):
        y, m = v1.year + (v1.month - 1 + i) // 12, (v1.month - 1 + i) % 12 + 1
        compra("Raiô", date(2026, 9, 20), "Fone", 80.0, R_, "Compras", i + 1, 5, date(y, m, 12))
    for dia, desc, v in [(date(2026, 8, 5), "Hotel", 400.0), (date(2026, 9, 5), "Passagem", 300.0), (date(2026, 10, 15), "Jantar", 210.0)]:
        compra("Platinum", dia, desc, v, P_, "Lazer")
    d["fixos"].append({"descricao": "Nuvem fotos", "valor": 19.9, "valorVariavel": "Não", "tolerancia": 0, "categoria": "Cartão", "subcategoria": "Assinaturas",
                       "natureza": "Fixa", "diaCobranca": 12, "cartao": "Raiô", "inicio": "12/01/2026", "fim": "", "ativo": "Sim"})
    return d

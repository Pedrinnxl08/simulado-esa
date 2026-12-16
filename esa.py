# ==============================================================================
# 1. IMPORTAÇÃO DAS BIBLIOTECAS
# ==============================================================================
import streamlit as st
import random
import json
import os
import time
import hashlib
import math
import ast
import operator
import textwrap
from datetime import datetime, timedelta

# ==============================================================================
# 2. CONFIGURAÇÃO INICIAL E TEMA TÁTICO MILITAR (EXÉRCITO BRASILEIRO / ESA)
# ==============================================================================
st.set_page_config(page_title="Simulado Tático ESA", page_icon="⚔️", layout="centered")

st.markdown("""
<style>
    /* Fundo principal Verde Selva Profundo */
    .stApp {
        background-color: #111713;
        color: #EAECE8;
    }

    /* Barra lateral Verde Tático Escuro com borda Dourado Insígnia */
    section[data-testid="stSidebar"] {
        background-color: #17201A;
        border-right: 1px solid #C5A059;
    }

    /* Títulos e Cabeçalhos */
    h1, h2, h3 {
        color: #EAECE8 !important;
        letter-spacing: 0.4px;
    }

    /* Métricas e Cronômetro estilo Display Digital Militar */
    div[data-testid="stMetric"] {
        background-color: #1B251F;
        border: 1px solid #35473B;
        border-left: 4px solid #C5A059;
        padding: 10px 14px;
        border-radius: 8px;
    }
    div[data-testid="stMetricValue"] {
        font-family: 'Courier New', Courier, monospace !important;
        color: #E5C17B !important;
        font-weight: 700 !important;
    }

    /* Alternativas estilo Placa de Identificação (Dog Tag) */
    div[role="radiogroup"] label {
        background-color: #1A241E;
        border: 1px solid #334439;
        border-left: 4px solid #C5A059;
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 6px;
        transition: all 0.15s ease-in-out;
        width: 100%;
    }
    div[role="radiogroup"] label:hover {
        background-color: #24332A;
        border-color: #C5A059;
    }

    /* Botões Principais (Verde-Oliva EB) e Secundários */
    .stButton > button[kind="primary"] {
        background-color: #4B633B !important;
        color: #FFFFFF !important;
        border: 1px solid #C5A059 !important;
        border-radius: 8px;
        font-weight: 600;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #5D7A4A !important;
        border-color: #E8C77B !important;
    }
    .stButton > button[kind="secondary"] {
        background-color: #1D2821 !important;
        color: #EAECE8 !important;
        border: 1px solid #3D5244 !important;
        border-radius: 8px;
    }
    .stButton > button[kind="secondary"]:hover {
        border-color: #C5A059 !important;
    }

    /* Cartão de Patente e Ordem de Missão */
    .badge-patente {
        background: linear-gradient(90deg, #1E2B22 0%, #2B3B2E 100%);
        border: 1px solid #C5A059;
        border-left: 6px solid #C5A059;
        padding: 10px 14px;
        border-radius: 8px;
        margin-bottom: 10px;
    }
    .badge-patente-titulo {
        color: #E5C17B;
        font-weight: 700;
        font-size: 1.05rem;
        text-transform: uppercase;
        letter-spacing: 0.8px;
    }
    .badge-patente-sub {
        color: #C8D1C9;
        font-size: 0.85rem;
    }

    /* Assinatura do Criador na Barra Lateral */
    .rodape-criador {
        margin-top: 18px;
        padding: 10px 12px;
        background-color: #121914;
        border: 1px solid #35473B;
        border-left: 3px solid #C5A059;
        border-radius: 6px;
        text-align: center;
        color: #C5A059;
        font-size: 0.82rem;
        font-weight: 600;
        letter-spacing: 0.4px;
    }

    /* Barras de Progresso Verde-Oliva / Dourado */
    div[data-testid="stProgress"] > div > div > div > div {
        background-color: #C5A059 !important;
    }
</style>
""", unsafe_allow_html=True)

NIVEIS_ORDEM = ["Básico", "Intermediário", "Avançado"]
ICONES_NIVEL = {
    "Básico": "🟢 Básico",
    "Intermediário": "🟡 Intermediário",
    "Avançado": "🔴 Avançado"
}

def normalizar_nivel(nivel_raw):
    val = str(nivel_raw or "").strip()
    if val in ["Iniciante", "Basico", "Básico"]:
        return "Básico"
    if val in ["Intermediario", "Intermediário"]:
        return "Intermediário"
    if val in ["Avancado", "Avançado"]:
        return "Avançado"
    return "Intermediário"

DISTRIBUICAO_PROVA_REAL = {
    "Matemática": 14,
    "Português": 14,
    "História do Brasil": 6,
    "Geografia do Brasil": 6,
    "Inglês": 10
}

PASTA_BASE = os.path.dirname(__file__)
CAMINHO_QUESTOES = os.path.join(PASTA_BASE, "questoes.json")
CAMINHO_HISTORICO = os.path.join(PASTA_BASE, "historico.json")
CAMINHO_CADERNO_ERROS = os.path.join(PASTA_BASE, "caderno_erros.json")
CAMINHO_CONFIG = os.path.join(PASTA_BASE, "config.json")
CAMINHO_EDITAL = os.path.join(PASTA_BASE, "edital_esa.pdf")

# ==============================================================================
# 3. CALCULADORA SEGURA, PATENTES, EXPORTADOR E FUNÇÕES DE DADOS
# ==============================================================================
OPERADORES_SEGUROS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

FUNCOES_MATEMATICAS = {
    "sqrt": math.sqrt,
    "raiz": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "abs": abs,
    "round": round,
    "pi": math.pi,
    "e": math.e,
}

def calcular_patente_militar(historico):
    total_q = sum(item.get("total_questoes", 0) for item in historico)
    media = (sum(item.get("nota_percentual", 0) for item in historico) / len(historico)) if historico else 0.0

    if total_q >= 600 and media >= 75.0:
        return "⚔️ 3º Sargento (Formado ESA)", f"{total_q} questões • Média {media:.1f}% • Prontidão Máxima", 1.0
    elif total_q >= 300 and media >= 60.0:
        faltam = max(0, 600 - total_q)
        return "🎖️ Cabo", f"{total_q} questões • Média {media:.1f}% • Próx. patente: 3º Sgt ({faltam} q / média 75%)", min(1.0, total_q / 600)
    elif total_q >= 100:
        faltam = max(0, 300 - total_q)
        return "🪖 Soldado", f"{total_q} questões • Média {media:.1f}% • Próx. patente: Cabo ({faltam} q / média 60%)", min(1.0, total_q / 300)
    else:
        faltam = max(0, 100 - total_q)
        return "🔰 Recruta", f"{total_q} questões • Média {media:.1f}% • Próx. patente: Soldado (faltam {faltam} q)", min(1.0, total_q / 100)

def calcular_expressao_segura(expressao):
    expr = expressao.strip().replace("^", "**").replace(",", ".")
    if not expr:
        return None

    def _avaliar_no(no):
        if isinstance(no, ast.Expression):
            return _avaliar_no(no.body)
        elif isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
            return no.value
        elif isinstance(no, ast.Name) and no.id in FUNCOES_MATEMATICAS:
            val = FUNCOES_MATEMATICAS[no.id]
            if isinstance(val, (int, float)):
                return val
            raise ValueError("Função precisa de parênteses.")
        elif isinstance(no, ast.BinOp) and type(no.op) in OPERADORES_SEGUROS:
            return OPERADORES_SEGUROS[type(no.op)](_avaliar_no(no.left), _avaliar_no(no.right))
        elif isinstance(no, ast.UnaryOp) and type(no.op) in OPERADORES_SEGUROS:
            return OPERADORES_SEGUROS[type(no.op)](_avaliar_no(no.operand))
        elif isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id in FUNCOES_MATEMATICAS:
            func = FUNCOES_MATEMATICAS[no.func.id]
            if callable(func):
                args = [_avaliar_no(arg) for arg in no.args]
                return func(*args)
        raise ValueError("Expressão inválida.")

    arvore = ast.parse(expr, mode="eval")
    return _avaliar_no(arvore)

def gerar_pdf_nativo(texto_completo):
    linhas_quebradas = []
    for paragrafo in texto_completo.splitlines():
        if not paragrafo.strip():
            linhas_quebradas.append("")
        else:
            linhas_quebradas.extend(textwrap.wrap(paragrafo, width=88, break_long_words=True))

    linhas_por_pagina = 48
    paginas = [
        linhas_quebradas[i:i + linhas_por_pagina]
        for i in range(0, max(1, len(linhas_quebradas)), linhas_por_pagina)
    ]

    objetos = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"",
        b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n"
    ]

    ids_paginas = []
    id_atual = 4

    for idx_pag, linhas_pag in enumerate(paginas, start=1):
        id_page = id_atual
        id_content = id_atual + 1
        id_atual += 2
        ids_paginas.append(f"{id_page} 0 R")

        comandos = [b"BT", b"/F1 10 Tf", b"50 785 Td", b"14 TL"]
        for linha in linhas_pag:
            segura = linha.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            segura_bytes = segura.encode("cp1252", errors="replace")
            comandos.append(b"(" + segura_bytes + b") Tj")
            comandos.append(b"T*")

        rodape = f"--- Pagina {idx_pag} de {len(paginas)} | Simulado Tatico ESA ---".encode("cp1252", errors="replace")
        comandos.append(b"0 -10 Td")
        comandos.append(b"(" + rodape + b") Tj")
        comandos.append(b"ET")

        stream_bytes = b"\n".join(comandos)
        obj_page = (
            f"{id_page} 0 obj\n"
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {id_content} 0 R >>\n"
            f"endobj\n"
        ).encode("ascii")

        obj_content = (
            f"{id_content} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )
        objetos.append(obj_page)
        objetos.append(obj_content)

    kids_str = " ".join(ids_paginas)
    objetos[1] = f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(paginas)} >>\nendobj\n".encode("ascii")

    pdf_final = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objetos:
        offsets.append(len(pdf_final))
        pdf_final.extend(obj)

    xref_pos = len(pdf_final)
    pdf_final.extend(f"xref\n0 {len(objetos) + 1}\n".encode("ascii"))
    pdf_final.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf_final.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    pdf_final.extend(
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF".encode("ascii")
    )
    return bytes(pdf_final)

def montar_texto_erros_sessao(erros, titulo_sessao, nota_pct, acertos, total_q, tempo_fmt):
    linhas = [
        "======================================================================",
        f"RELATORIO DE COMBATE - REVISAO DE BAIXAS ({titulo_sessao.upper()})",
        f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"Desempenho: {acertos}/{total_q} acertos ({nota_pct:.1f}%) | Tempo: {tempo_fmt}",
        "======================================================================",
        ""
    ]
    for idx, erro in enumerate(erros, start=1):
        linhas.extend([
            f"[{idx}] QUESTAO {erro['numero']} | {erro['materia']} ({normalizar_nivel(erro['nivel'])})",
            f"Enunciado: {erro['pergunta']}",
            f"Sua resposta: {erro['sua_resposta']}",
            f"Gabarito correto: {erro['correta']}",
            f"Explicacao: {erro['explicacao']}",
            "----------------------------------------------------------------------",
            ""
        ])
    return "\n".join(linhas)

def montar_texto_caderno_completo(lista_caderno):
    linhas = [
        "======================================================================",
        "CADERNO DE BAIXAS E REVISAO TATICA - CONCURSO ESA",
        f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Pendentes: {len(lista_caderno)} questoes",
        "Regra de dominio: acertar 2 vezes seguidas para eliminar do caderno.",
        "======================================================================",
        ""
    ]
    for idx, item in enumerate(lista_caderno, start=1):
        linhas.append(
            f"[{idx}] {item['materia']} ({normalizar_nivel(item['nivel'])}) | Progresso: {item['acertos_seguidos']}/2 | Errada {item['vezes_errada']}x"
        )
        linhas.append(f"Enunciado: {item['pergunta']}")
        for alt in item["alternativas"]:
            marcador = "  [CORRETA] " if alt.startswith(item["correta"]) else "            "
            linhas.append(f"{marcador}{alt}")
        linhas.append(f"Explicacao: {item['explicacao']}")
        linhas.append("----------------------------------------------------------------------")
        linhas.append("")
    return "\n".join(linhas)

def gerar_id_questao(questao):
    chave = f"{questao['materia']}|{questao['pergunta']}".encode("utf-8")
    return hashlib.md5(chave).hexdigest()[:12]

@st.cache_data
def carregar_questoes_cache(caminho_arquivo, ultima_modificacao):
    with open(caminho_arquivo, "r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)
        for q in dados:
            q["nivel"] = normalizar_nivel(q.get("nivel", "Intermediário"))
            q["id"] = gerar_id_questao(q)
        return dados

def obter_banco_atualizado():
    try:
        timestamp_modificacao = os.path.getmtime(CAMINHO_QUESTOES)
        return carregar_questoes_cache(CAMINHO_QUESTOES, timestamp_modificacao)
    except FileNotFoundError:
        st.error("❌ Arquivo 'questoes.json' não encontrado na mesma pasta do programa!")
        st.stop()
    except json.JSONDecodeError as erro:
        st.error(f"❌ Erro de formatação no arquivo 'questoes.json': {erro}")
        st.stop()

def salvar_banco_questoes(lista_questoes):
    dados_limpos = []
    for q in lista_questoes:
        dados_limpos.append({
            "materia": q["materia"],
            "nivel": normalizar_nivel(q["nivel"]),
            "pergunta": q["pergunta"],
            "alternativas": q["alternativas"],
            "correta": q["correta"],
            "explicacao": q["explicacao"]
        })
    with open(CAMINHO_QUESTOES, "w", encoding="utf-8") as arquivo:
        json.dump(dados_limpos, arquivo, ensure_ascii=False, indent=4)
    st.cache_data.clear()

def processar_e_importar_lote(texto_json, banco_existente):
    conteudo = texto_json.strip()
    if not conteudo:
        return False, "Cole um bloco JSON válido antes de importar.", 0, 0

    if not conteudo.startswith("["):
        conteudo = conteudo.rstrip(",")
        conteudo = f"[{conteudo}]"

    try:
        dados_importados = json.loads(conteudo)
    except json.JSONDecodeError as erro:
        return False, f"Erro de sintaxe no JSON colado: {erro}", 0, 0

    if isinstance(dados_importados, dict):
        dados_importados = [dados_importados]

    if not isinstance(dados_importados, list):
        return False, "O JSON precisa conter uma lista de questões.", 0, 0

    ids_existentes = {q.get("id") or gerar_id_questao(q) for q in banco_existente}
    novo_banco = list(banco_existente)
    adicionadas = 0
    duplicadas = 0

    for idx, item in enumerate(dados_importados, start=1):
        if not isinstance(item, dict):
            return False, f"O item #{idx} não é um objeto JSON válido.", 0, 0

        campos_necessarios = ["materia", "pergunta", "alternativas", "correta", "explicacao"]
        faltando = [c for c in campos_necessarios if c not in item or not item[c]]
        if faltando:
            return False, f"Questão #{idx} está incompleta (faltando: {', '.join(faltando)}).", 0, 0

        if not isinstance(item["alternativas"], list) or len(item["alternativas"]) < 2:
            return False, f"Questão #{idx} precisa ter uma lista de alternativas.", 0, 0

        correta_norm = str(item["correta"]).strip().upper()
        if correta_norm not in ["A", "B", "C", "D", "E"]:
            return False, f"Questão #{idx} possui alternativa correta inválida ('{item['correta']}').", 0, 0

        nivel_norm = normalizar_nivel(item.get("nivel", "Intermediário"))

        questao_validada = {
            "materia": str(item["materia"]).strip(),
            "nivel": nivel_norm,
            "pergunta": str(item["pergunta"]).strip(),
            "alternativas": [str(a).strip() for a in item["alternativas"]],
            "correta": correta_norm,
            "explicacao": str(item["explicacao"]).strip()
        }

        q_id = gerar_id_questao(questao_validada)
        if q_id in ids_existentes:
            duplicadas += 1
        else:
            ids_existentes.add(q_id)
            novo_banco.append(questao_validada)
            adicionadas += 1

    if adicionadas > 0:
        salvar_banco_questoes(novo_banco)

    return True, "Importação concluída com sucesso!", adicionadas, duplicadas

def carregar_configuracoes():
    if not os.path.exists(CAMINHO_CONFIG):
        return {"meta_diaria": 20}
    try:
        with open(CAMINHO_CONFIG, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
            if "meta_diaria" not in dados:
                dados["meta_diaria"] = 20
            return dados
    except (json.JSONDecodeError, IOError):
        return {"meta_diaria": 20}

def salvar_configuracoes(config):
    with open(CAMINHO_CONFIG, "w", encoding="utf-8") as arquivo:
        json.dump(config, arquivo, ensure_ascii=False, indent=4)

def carregar_historico():
    if not os.path.exists(CAMINHO_HISTORICO):
        return []
    try:
        with open(CAMINHO_HISTORICO, "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except (json.JSONDecodeError, IOError):
        return []

def salvar_resultado_historico(registro):
    historico = carregar_historico()
    historico.append(registro)
    with open(CAMINHO_HISTORICO, "w", encoding="utf-8") as arquivo:
        json.dump(historico, arquivo, ensure_ascii=False, indent=4)

def limpar_historico():
    if os.path.exists(CAMINHO_HISTORICO):
        os.remove(CAMINHO_HISTORICO)

def calcular_metas_e_ofensiva(historico, meta_diaria):
    hoje = datetime.now().date()
    questoes_por_dia = {}

    for item in historico:
        data_str = item.get("data", "")[:10]
        try:
            dia_obj = datetime.strptime(data_str, "%d/%m/%Y").date()
            por_mat = item.get("por_materia", {})
            qtd_feita = sum(d.get("total", 0) for d in por_mat.values()) if por_mat else item.get("total_questoes", 0)
            questoes_por_dia[dia_obj] = questoes_por_dia.get(dia_obj, 0) + qtd_feita
        except ValueError:
            continue

    feitas_hoje = questoes_por_dia.get(hoje, 0)
    dias_meta_batida = sorted([dia for dia, qtd in questoes_por_dia.items() if qtd >= meta_diaria])

    recorde_ofensiva = 0
    sequencia_temp = 0
    dia_anterior = None
    for dia in dias_meta_batida:
        if dia_anterior is not None and (dia - dia_anterior).days == 1:
            sequencia_temp += 1
        else:
            sequencia_temp = 1
        if sequencia_temp > recorde_ofensiva:
            recorde_ofensiva = sequencia_temp
        dia_anterior = dia

    set_dias_batidos = set(dias_meta_batida)
    ofensiva_atual = 0
    if hoje in set_dias_batidos:
        cursor = hoje
    elif (hoje - timedelta(days=1)) in set_dias_batidos:
        cursor = hoje - timedelta(days=1)
    else:
        cursor = None

    while cursor is not None and cursor in set_dias_batidos:
        ofensiva_atual += 1
        cursor -= timedelta(days=1)

    return feitas_hoje, ofensiva_atual, recorde_ofensiva

def gerar_plano_estudos_inteligente(historico, caderno, materias_banco, meta_diaria):
    stats = {
        mat: {"acertos": 0, "total": 0, "pendentes_caderno": 0}
        for mat in materias_banco
    }

    for item in historico:
        for mat, d in item.get("por_materia", {}).items():
            if mat not in stats:
                stats[mat] = {"acertos": 0, "total": 0, "pendentes_caderno": 0}
            stats[mat]["acertos"] += d.get("acertos", 0)
            stats[mat]["total"] += d.get("total", 0)

    for err_item in caderno.values():
        mat = err_item.get("materia")
        if mat in stats:
            stats[mat]["pendentes_caderno"] += 1

    ranking = []
    for mat, s in stats.items():
        taxa = (s["acertos"] / s["total"]) * 100 if s["total"] > 0 else -1.0
        ranking.append({
            "materia": mat,
            "taxa": taxa,
            "acertos": s["acertos"],
            "total": s["total"],
            "pendentes": s["pendentes_caderno"]
        })

    ranking.sort(key=lambda x: (x["taxa"], -x["pendentes"]))

    alvo_total = max(5, min(50, int(meta_diaria)))
    plano_distribuicao = []

    if len(ranking) == 1:
        r0 = ranking[0]
        niveis = ["Básico", "Intermediário"] if r0["taxa"] < 65 else ["Intermediário", "Avançado"]
        plano_distribuicao.append({
            "materia": r0["materia"],
            "qtd": alvo_total,
            "taxa": r0["taxa"],
            "pendentes": r0["pendentes"],
            "niveis": niveis
        })
    elif len(ranking) == 2:
        pesos = [0.65, 0.35]
        qtds = [max(1, round(alvo_total * pesos[0])), max(1, alvo_total - round(alvo_total * pesos[0]))]
        for r, q_qtd in zip(ranking[:2], qtds):
            niveis = ["Básico", "Intermediário"] if r["taxa"] < 65 else ["Intermediário", "Avançado"]
            plano_distribuicao.append({
                "materia": r["materia"],
                "qtd": q_qtd,
                "taxa": r["taxa"],
                "pendentes": r["pendentes"],
                "niveis": niveis
            })
    elif len(ranking) >= 3:
        q1 = max(1, round(alvo_total * 0.50))
        q2 = max(1, round(alvo_total * 0.30))
        q3 = max(1, alvo_total - q1 - q2)
        for r, q_qtd in zip(ranking[:3], [q1, q2, q3]):
            niveis = ["Básico", "Intermediário"] if r["taxa"] < 65 else ["Intermediário", "Avançado"]
            plano_distribuicao.append({
                "materia": r["materia"],
                "qtd": q_qtd,
                "taxa": r["taxa"],
                "pendentes": r["pendentes"],
                "niveis": niveis
            })

    return ranking, plano_distribuicao

def carregar_caderno_erros():
    if not os.path.exists(CAMINHO_CADERNO_ERROS):
        return {}
    try:
        with open(CAMINHO_CADERNO_ERROS, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
            for v in dados.values():
                v["nivel"] = normalizar_nivel(v.get("nivel", "Intermediário"))
            return dados
    except (json.JSONDecodeError, IOError):
        return {}

def salvar_caderno_erros(caderno):
    with open(CAMINHO_CADERNO_ERROS, "w", encoding="utf-8") as arquivo:
        json.dump(caderno, arquivo, ensure_ascii=False, indent=4)

def registrar_resposta_no_caderno(questao, acertou):
    caderno = carregar_caderno_erros()
    q_id = questao.get("id") or gerar_id_questao(questao)

    if not acertou:
        if q_id in caderno:
            caderno[q_id]["vezes_errada"] += 1
            caderno[q_id]["acertos_seguidos"] = 0
            caderno[q_id]["ultimo_erro"] = datetime.now().strftime("%d/%m/%Y %H:%M")
        else:
            caderno[q_id] = {
                "id": q_id,
                "materia": questao["materia"],
                "nivel": normalizar_nivel(questao["nivel"]),
                "pergunta": questao["pergunta"],
                "alternativas": questao["alternativas"],
                "correta": questao["correta"],
                "explicacao": questao["explicacao"],
                "vezes_errada": 1,
                "acertos_seguidos": 0,
                "ultimo_erro": datetime.now().strftime("%d/%m/%Y %H:%M")
            }
        salvar_caderno_erros(caderno)
        return "adicionada"
    else:
        if q_id in caderno:
            caderno[q_id]["acertos_seguidos"] += 1
            if caderno[q_id]["acertos_seguidos"] >= 2:
                del caderno[q_id]
                salvar_caderno_erros(caderno)
                return "dominada"
            else:
                salvar_caderno_erros(caderno)
                return "progresso_1_de_2"
    return "normal"

def limpar_caderno_erros():
    if os.path.exists(CAMINHO_CADERNO_ERROS):
        os.remove(CAMINHO_CADERNO_ERROS)

banco_completo = obter_banco_atualizado()
materias_disponiveis = sorted(list(set(q["materia"] for q in banco_completo)))
config_atual = carregar_configuracoes()

# ==============================================================================
# 4. FUNÇÕES PARA INICIAR E APURAR O SIMULADO (TRAVADO APÓS INICIAR)
# ==============================================================================
def obter_tempo_decorrido_atual():
    """Retorna exatamente quantos segundos se passaram desde o início da operação."""
    if st.session_state.get("cronometro_rodando", False) and st.session_state.get("inicio_trecho_atual") is not None:
        return int(time.time() - st.session_state.inicio_trecho_atual)
    return 0

def resetar_estado_prova(
    selecionadas,
    tempo_minutos,
    modo_prova_real=False,
    modo_caderno_erros=False,
    modo_recomendado=False,
    iniciar_cronometro_agora=True
):
    st.session_state.questoes = selecionadas
    st.session_state.indice = 0
    st.session_state.respostas_usuario = {}
    st.session_state.questoes_confirmadas = {}
    st.session_state.marcadas_revisao = set()
    st.session_state.rascunhos = {}
    st.session_state.prova_finalizada = False
    st.session_state.acertos = 0
    st.session_state.desempenho = {}
    st.session_state.desempenho_nivel = {}
    st.session_state.erros = []
    st.session_state.tempo_limite_seg = tempo_minutos * 60
    st.session_state.tempo_esgotado = False
    st.session_state.tempo_final = None
    st.session_state.modo_prova_real = modo_prova_real
    st.session_state.modo_caderno_erros = modo_caderno_erros
    st.session_state.modo_recomendado = modo_recomendado
    st.session_state.resultado_salvo = False

    if iniciar_cronometro_agora:
        st.session_state.cronometro_rodando = True
        st.session_state.inicio_trecho_atual = time.time()
    else:
        st.session_state.cronometro_rodando = False
        st.session_state.inicio_trecho_atual = None

def finalizar_e_apurar_prova():
    if st.session_state.get("prova_finalizada", False):
        return

    if st.session_state.tempo_final is None:
        st.session_state.tempo_final = obter_tempo_decorrido_atual()
    st.session_state.cronometro_rodando = False
    st.session_state.inicio_trecho_atual = None

    questoes = st.session_state.questoes
    respostas = st.session_state.get("respostas_usuario", {})
    confirmadas_treino = st.session_state.get("questoes_confirmadas", {})
    eh_prova_real = st.session_state.get("modo_prova_real", False)

    acertos = 0
    desempenho = {}
    desempenho_nivel = {}
    erros = []

    for idx, q in enumerate(questoes):
        materia = q["materia"]
        nivel = normalizar_nivel(q["nivel"])

        if materia not in desempenho:
            desempenho[materia] = {"acertos": 0, "total": 0}
        desempenho[materia]["total"] += 1

        if nivel not in desempenho_nivel:
            desempenho_nivel[nivel] = {"acertos": 0, "total": 0}
        desempenho_nivel[nivel]["total"] += 1

        escolha = respostas.get(idx)
        letra_escolhida = escolha[0] if escolha else None
        acertou = (letra_escolhida == q["correta"])

        if eh_prova_real or (idx not in confirmadas_treino):
            if escolha is not None:
                registrar_resposta_no_caderno(q, acertou)

        if acertou:
            acertos += 1
            desempenho[materia]["acertos"] += 1
            desempenho_nivel[nivel]["acertos"] += 1
        else:
            texto_correta = next(
                (alt for alt in q["alternativas"] if alt.startswith(q["correta"])),
                q["correta"]
            )
            erros.append({
                "numero": idx + 1,
                "materia": materia,
                "nivel": nivel,
                "pergunta": q["pergunta"],
                "sua_resposta": escolha if escolha else "⚠️ Deixada em branco",
                "correta": texto_correta,
                "explicacao": q["explicacao"]
            })

    st.session_state.acertos = acertos
    st.session_state.desempenho = desempenho
    st.session_state.desempenho_nivel = desempenho_nivel
    st.session_state.erros = erros
    st.session_state.prova_finalizada = True

def iniciar_novo_simulado(materias_selecionadas, niveis_selecionados, qtd_questoes, tempo_minutos, modo_progressivo, iniciar_cronometro_agora=True):
    filtradas = [
        q for q in banco_completo
        if q["materia"] in materias_selecionadas and normalizar_nivel(q["nivel"]) in niveis_selecionados
    ]
    random.shuffle(filtradas)
    selecionadas = filtradas[:qtd_questoes]

    if modo_progressivo:
        selecionadas.sort(key=lambda q: NIVEIS_ORDEM.index(normalizar_nivel(q["nivel"])))

    resetar_estado_prova(
        selecionadas,
        tempo_minutos,
        modo_prova_real=False,
        modo_caderno_erros=False,
        iniciar_cronometro_agora=iniciar_cronometro_agora
    )

def iniciar_prova_real():
    selecionadas = []
    usadas_ids = set()

    for mat, qtd_meta in DISTRIBUICAO_PROVA_REAL.items():
        pool_mat = [q for q in banco_completo if q["materia"] == mat]
        random.shuffle(pool_mat)
        escolhidas_mat = pool_mat[:qtd_meta]
        for q in escolhidas_mat:
            selecionadas.append(q)
            usadas_ids.add(q["id"])

    if len(selecionadas) < 50:
        restantes = [q for q in banco_completo if q["id"] not in usadas_ids]
        random.shuffle(restantes)
        faltam = 50 - len(selecionadas)
        selecionadas.extend(restantes[:faltam])

    resetar_estado_prova(
        selecionadas,
        tempo_minutos=240,
        modo_prova_real=True,
        modo_caderno_erros=False,
        iniciar_cronometro_agora=True
    )

def iniciar_treino_caderno_erros():
    caderno = carregar_caderno_erros()
    lista_erros = list(caderno.values())
    random.shuffle(lista_erros)
    lista_erros.sort(key=lambda item: (item["acertos_seguidos"], -item["vezes_errada"]))
    tempo_min = max(3, len(lista_erros) * 3)
    resetar_estado_prova(
        lista_erros,
        tempo_minutos=tempo_min,
        modo_prova_real=False,
        modo_caderno_erros=True,
        iniciar_cronometro_agora=True
    )

def iniciar_treino_recomendado(plano_distribuicao):
    selecionadas = []
    usadas_ids = set()

    for item_plano in plano_distribuicao:
        mat = item_plano["materia"]
        qtd_alvo = item_plano["qtd"]
        niveis_alvo = item_plano["niveis"]

        pool_ideal = [q for q in banco_completo if q["materia"] == mat and normalizar_nivel(q["nivel"]) in niveis_alvo]
        random.shuffle(pool_ideal)
        escolhidas = pool_ideal[:qtd_alvo]

        if len(escolhidas) < qtd_alvo:
            ids_temp = {q["id"] for q in escolhidas}
            pool_extra = [q for q in banco_completo if q["materia"] == mat and q["id"] not in ids_temp]
            random.shuffle(pool_extra)
            escolhidas.extend(pool_extra[:qtd_alvo - len(escolhidas)])

        for q in escolhidas:
            if q["id"] not in usadas_ids:
                selecionadas.append(q)
                usadas_ids.add(q["id"])

    selecionadas.sort(key=lambda q: NIVEIS_ORDEM.index(normalizar_nivel(q["nivel"])))
    tempo_min = max(5, len(selecionadas) * 3)
    resetar_estado_prova(
        selecionadas,
        tempo_minutos=tempo_min,
        modo_prova_real=False,
        modo_caderno_erros=False,
        modo_recomendado=True,
        iniciar_cronometro_agora=True
    )

if "questoes" not in st.session_state:
    iniciar_novo_simulado(
        materias_disponiveis,
        NIVEIS_ORDEM,
        min(10, len(banco_completo)),
        min(10, len(banco_completo)) * 3,
        modo_progressivo=True,
        iniciar_cronometro_agora=False
    )

if "cronometro_rodando" not in st.session_state:
    st.session_state.cronometro_rodando = False
if "inicio_trecho_atual" not in st.session_state:
    st.session_state.inicio_trecho_atual = None

# ==============================================================================
# 5. FRAGMENTO DO CRONÔMETRO DIGITAL IRREVERSÍVEL APÓS INICIADO
# ==============================================================================
@st.fragment(run_every=1)
def exibir_cronometro():
    total_q = len(st.session_state.questoes)
    if total_q == 0:
        return

    if st.session_state.get("prova_finalizada", False) or st.session_state.tempo_esgotado:
        tempo_gasto = st.session_state.tempo_final if st.session_state.tempo_final is not None else obter_tempo_decorrido_atual()
        mins, segs = divmod(tempo_gasto, 60)
        horas, mins = divmod(mins, 60)
        st.metric("⏱️ Tempo de Missão", f"{horas:02d}:{mins:02d}:{segs:02d}")
        return

    decorrido = obter_tempo_decorrido_atual()
    limite_seg = st.session_state.tempo_limite_seg
    restante = max(0, limite_seg - decorrido)

    # Ainda não iniciado: exibe 00:00:00 e apenas o botão Iniciar
    if not st.session_state.cronometro_rodando:
        mins_l, segs_l = divmod(limite_seg, 60)
        horas_l, mins_l = divmod(mins_l, 60)

        st.metric("⏱️ Cronômetro Zerado", "00:00:00")
        st.caption(f"Limite: `{horas_l:02d}:{mins_l:02d}:{segs_l:02d}` • Inicia com o simulado.")

        if st.button("▶️ Iniciar Cronômetro", key="btn_start_timer_side", type="primary", use_container_width=True):
            st.session_state.cronometro_rodando = True
            st.session_state.inicio_trecho_atual = time.time()
            st.rerun()
        return

    # Já iniciado: contagem contínua sem botões de pausar ou zerar
    if restante <= 0:
        st.session_state.tempo_esgotado = True
        st.session_state.tempo_final = limite_seg
        st.session_state.cronometro_rodando = False
        finalizar_e_apurar_prova()
        st.rerun()
    else:
        mins_d, segs_d = divmod(decorrido, 60)
        horas_d, mins_d = divmod(mins_d, 60)

        mins_r, segs_r = divmod(restante, 60)
        horas_r, mins_r = divmod(mins_r, 60)

        st.metric("⏱️ Tempo Decorrido", f"{horas_d:02d}:{mins_d:02d}:{segs_d:02d}")
        st.caption(f"⏳ Restante: **{horas_r:02d}:{mins_r:02d}:{segs_r:02d}**")
        st.caption("🔒 Cronômetro em andamento (sem pausa)")

        if restante <= 60:
            st.error("⚠️ ALERTA: Menos de 1 minuto!")

# ==============================================================================
# 6. BARRA LATERAL (CARTÃO-RESPOSTA TÁTICO, MISSÃO DIÁRIA, EDITAL E OPERAÇÕES)
# ==============================================================================
caderno_atual = carregar_caderno_erros()
qtd_pendentes_caderno = len(caderno_atual)
total_questoes = len(st.session_state.questoes)
prova_em_andamento = (total_questoes > 0) and (not st.session_state.get("prova_finalizada", False)) and (not st.session_state.tempo_esgotado)

with st.sidebar:
    st.header("⏱️ Cronômetro")
    exibir_cronometro()

    if prova_em_andamento:
        st.divider()
        st.header("📋 Cartão-Resposta Tático")
        qtd_resp = len(st.session_state.respostas_usuario)
        qtd_marc = len(st.session_state.marcadas_revisao)
        st.caption(f"✅ Respondidas: **{qtd_resp}/{total_questoes}** | 🚩 Revisar: **{qtd_marc}**")

        cols_por_linha = 5
        for inicio_linha in range(0, total_questoes, cols_por_linha):
            cols = st.columns(cols_por_linha)
            for offset in range(cols_por_linha):
                idx_q = inicio_linha + offset
                if idx_q < total_questoes:
                    eh_atual = (idx_q == st.session_state.indice)
                    esta_marcada = (idx_q in st.session_state.marcadas_revisao)
                    esta_respondida = (idx_q in st.session_state.respostas_usuario)

                    if esta_marcada:
                        rotulo = f"🚩{idx_q + 1}"
                    elif esta_respondida:
                        letra_m = st.session_state.respostas_usuario[idx_q][0]
                        rotulo = f"{idx_q + 1}{letra_m}"
                    else:
                        rotulo = f"{idx_q + 1}"

                    tipo_btn = "primary" if eh_atual else "secondary"
                    if cols[offset].button(rotulo, key=f"nav_grid_{idx_q}", type=tipo_btn, use_container_width=True):
                        st.session_state.indice = idx_q
                        st.rerun()

        st.caption("Legenda: 🟢 Atual | 🚩 Revisar | `1A` Respondida | `1` Em branco")

    st.divider()
    st.header("🎯 Missão Diária")
    nova_meta = st.number_input(
        "Alvo de questões por dia:",
        min_value=5,
        max_value=200,
        value=int(config_atual.get("meta_diaria", 20)),
        step=5
    )
    if nova_meta != config_atual.get("meta_diaria", 20):
        config_atual["meta_diaria"] = int(nova_meta)
        salvar_configuracoes(config_atual)
        st.rerun()

    st.divider()
    st.header("📄 Documento Oficial")
    if os.path.exists(CAMINHO_EDITAL):
        with open(CAMINHO_EDITAL, "rb") as arquivo_pdf:
            st.download_button(
                label="📥 Baixar Edital da ESA (PDF)",
                data=arquivo_pdf,
                file_name="Edital_Concurso_ESA.pdf",
                mime="application/pdf",
                use_container_width=True
            )
    else:
        st.info("💡 Salve o PDF como **edital_esa.pdf** na pasta para ativar.")

    st.divider()
    st.header("🎖️ Operação Real")
    if st.button(
        "🎖️ Iniciar Prova Real (ESA)",
        type="primary",
        use_container_width=True,
        help="50 questões nos moldes oficiais da ESA, 4h de duração e cronômetro contínuo."
    ):
        iniciar_prova_real()
        st.rerun()

    st.divider()
    st.header("🧠 Caderno de Baixas")
    st.metric("Alvos Pendentes", f"{qtd_pendentes_caderno} questões")
    if qtd_pendentes_caderno > 0:
        if st.button(
            f"🧠 Treinar Meus Erros ({qtd_pendentes_caderno})",
            use_container_width=True
        ):
            iniciar_treino_caderno_erros()
            st.rerun()
    else:
        st.caption("✅ Nenhuma pendência no caderno de baixas!")

    st.divider()
    st.header("📚 Arsenal de Questões")
    total_banco = len(banco_completo)
    st.metric("Munição Disponível", f"{total_banco} questões")

    with st.expander("📊 Ver efetivo por matéria"):
        st.markdown("**Por Matéria:**")
        for mat in materias_disponiveis:
            qtd_mat = sum(1 for q in banco_completo if q["materia"] == mat)
            st.write(f"• {mat}: **{qtd_mat}**")

        st.markdown("**Por Nível:**")
        for niv in NIVEIS_ORDEM:
            qtd_niv = sum(1 for q in banco_completo if normalizar_nivel(q["nivel"]) == niv)
            st.write(f"• {ICONES_NIVEL[niv]}: **{qtd_niv}**")

    if st.button("🔄 Sincronizar Arsenal", use_container_width=True):
        st.rerun()

    st.divider()
    st.header("⚙️ Treino Personalizado")

    materias_escolhidas = st.multiselect(
        "Escolha as matérias:",
        options=materias_disponiveis,
        default=materias_disponiveis,
        placeholder="Selecione pelo menos uma..."
    )

    niveis_disponiveis = [n for n in NIVEIS_ORDEM if any(normalizar_nivel(q["nivel"]) == n for q in banco_completo)]
    niveis_escolhidos = st.multiselect(
        "Nível de dificuldade:",
        options=niveis_disponiveis,
        default=niveis_disponiveis,
        placeholder="Selecione pelo menos um nível..."
    )

    modo_escada = st.checkbox(
        "📈 Modo Progressivo (Básico → Avançado)",
        value=True
    )

    total_disponivel = len([
        q for q in banco_completo
        if q["materia"] in materias_escolhidas and normalizar_nivel(q["nivel"]) in niveis_escolhidos
    ])

    if total_disponivel > 0:
        st.caption(f"🔎 **{total_disponivel}** questões disponíveis com os filtros atuais.")
        if total_disponivel == 1:
            qtd_escolhida = 1
        else:
            qtd_escolhida = st.slider(
                "Quantidade de questões:",
                min_value=1,
                max_value=total_disponivel,
                value=min(10, total_disponivel)
            )

        tempo_escolhido = st.number_input(
            "Tempo de missão (minutos):",
            min_value=1,
            max_value=300,
            value=qtd_escolhida * 3,
            step=1
        )

        if st.button("🚀 Iniciar Operação", use_container_width=True):
            iniciar_novo_simulado(
                materias_escolhidas,
                niveis_escolhidos,
                qtd_escolhida,
                tempo_escolhido,
                modo_escada,
                iniciar_cronometro_agora=True
            )
            st.rerun()
    else:
        st.warning("⚠️ Nenhuma questão encontrada com essa combinação.")

    st.markdown('<div class="rodape-criador">Criado by Pedro H Ferreira S.</div>', unsafe_allow_html=True)

# ==============================================================================
# 7. ÁREA PRINCIPAL: PATENTE, BOLETIM DE MISSÃO, RADAR DE FRAQUEZAS E 4 ABAS
# ==============================================================================
eh_prova_real = st.session_state.get("modo_prova_real", False)
eh_caderno_erros = st.session_state.get("modo_caderno_erros", False)
eh_recomendado = st.session_state.get("modo_recomendado", False)

if eh_prova_real:
    st.title("🎖️ OPERAÇÃO REAL — CONCURSO ESA")
elif eh_caderno_erros:
    st.title("🧠 NEUTRALIZAÇÃO DE ERROS — ESA")
elif eh_recomendado:
    st.title("📡 MISSÃO TÁTICA — FOCO NAS FRAQUEZAS")
else:
    st.title("⚔️ SIMULADO PREPARATÓRIO — ESA")

historico_geral = carregar_historico()
patente_nome, patente_detalhes, patente_progresso = calcular_patente_militar(historico_geral)

st.markdown(f"""
<div class="badge-patente">
    <div class="badge-patente-titulo">PATENTE ATUAL: {patente_nome}</div>
    <div class="badge-patente-sub">{patente_detalhes}</div>
</div>
""", unsafe_allow_html=True)

meta_dia_valor = int(config_atual.get("meta_diaria", 20))
feitas_hoje, ofensiva_atual, recorde_ofensiva = calcular_metas_e_ofensiva(historico_geral, meta_dia_valor)
ranking_fraquezas, plano_dia_inteligente = gerar_plano_estudos_inteligente(
    historico_geral,
    caderno_atual,
    materias_disponiveis,
    meta_dia_valor
)

with st.container(border=True):
    col_m1, col_m2, col_m3 = st.columns([2, 1.2, 1.2])
    with col_m1:
        faltam_hoje = max(0, meta_dia_valor - feitas_hoje)
        if faltam_hoje == 0:
            st.markdown(f"🎯 **Missão Diária Cumprida!** ({feitas_hoje}/{meta_dia_valor} questões)")
        else:
            st.markdown(f"🎯 **Ordem do Dia:** {feitas_hoje} / {meta_dia_valor} questões *(faltam {faltam_hoje})*")
        st.progress(min(1.0, feitas_hoje / meta_dia_valor))

    with col_m2:
        sufixo_dia = "dia" if ofensiva_atual == 1 else "dias"
        st.metric("🔥 Dias em Operação", f"{ofensiva_atual} {sufixo_dia}")

    with col_m3:
        sufixo_rec = "dia" if recorde_ofensiva == 1 else "dias"
        st.metric("🏆 Recorde", f"{recorde_ofensiva} {sufixo_rec}")

    if plano_dia_inteligente:
        resumo_itens = []
        for p in plano_dia_inteligente:
            status_txt = "nova" if p["taxa"] < 0 else f"{p['taxa']:.0f}%"
            resumo_itens.append(f"**{p['qtd']}x {p['materia']}** ({status_txt})")

        st.divider()
        col_rec_txt, col_rec_btn = st.columns([2.2, 1.3])
        with col_rec_txt:
            st.caption("📡 **Radar Tático (Diretriz de Estudo Recomendada):**")
            st.markdown(" • ".join(resumo_itens))
        with col_rec_btn:
            if st.button("🎯 Iniciar Missão Recomendada", type="primary", use_container_width=True):
                iniciar_treino_recomendado(plano_dia_inteligente)
                st.rerun()

aba_simulado, aba_caderno, aba_evolucao, aba_editor = st.tabs([
    "📝 Campo de Prova",
    f"🧠 Caderno de Baixas ({qtd_pendentes_caderno})",
    "📡 Radar & Evolução",
    "➕ Arsenal de Questões"
])

# ------------------------------------------------------------------------------
# ABA 1: EXECUÇÃO DO SIMULADO
# ------------------------------------------------------------------------------
with aba_simulado:
    indice_atual = st.session_state.indice

    if total_questoes == 0:
        st.info("👈 Configure as matérias na barra lateral, inicie a Operação Real ou treine seu Caderno de Baixas.")

    elif not st.session_state.get("prova_finalizada", False) and not st.session_state.tempo_esgotado:
        if not st.session_state.cronometro_rodando:
            c_t_info, c_t_btn = st.columns([2.2, 1.2])
            with c_t_info:
                st.info("⏱️ Cronômetro zerado (`00:00:00`). Inicia automaticamente ao começar um simulado ou ao confirmar a 1ª questão.")
            with c_t_btn:
                if st.button("▶️ Iniciar Agora", key="btn_start_timer_main", type="primary", use_container_width=True):
                    st.session_state.cronometro_rodando = True
                    st.session_state.inicio_trecho_atual = time.time()
                    st.rerun()

        q = st.session_state.questoes[indice_atual]
        nivel_q_atual = normalizar_nivel(q["nivel"])
        qtd_respondidas = len(st.session_state.respostas_usuario)

        st.progress(
            qtd_respondidas / total_questoes,
            text=f"Alvo {indice_atual + 1} de {total_questoes} | Concluídos: {qtd_respondidas}/{total_questoes}"
        )

        col_mat, col_niv, col_flag = st.columns([3, 1.5, 1.5])
        col_mat.subheader(f"Questão {indice_atual + 1} — {q['materia']}")

        if not eh_prova_real:
            col_niv.markdown(f"#### {ICONES_NIVEL.get(nivel_q_atual, nivel_q_atual)}")

        ja_marcada = indice_atual in st.session_state.marcadas_revisao
        texto_flag = "🚩 Marcada" if ja_marcada else "🏳️ Revisar"
        if col_flag.button(texto_flag, key=f"flag_btn_{indice_atual}", use_container_width=True, help="Destaca esta questão no Cartão-Resposta Tático."):
            if ja_marcada:
                st.session_state.marcadas_revisao.remove(indice_atual)
            else:
                st.session_state.marcadas_revisao.add(indice_atual)
            st.rerun()

        if eh_caderno_erros:
            info_q = caderno_atual.get(q.get("id", ""), {})
            acertos_seg = info_q.get("acertos_seguidos", 0)
            vezes_err = info_q.get("vezes_errada", 1)
            st.caption(f"🎯 Progresso de neutralização: **{acertos_seg}/2 acertos seguidos** (Errada {vezes_err}x anteriormente)")

        st.markdown(f"**{q['pergunta']}**")

        resposta_salva = st.session_state.respostas_usuario.get(indice_atual)
        indice_opcao = q["alternativas"].index(resposta_salva) if resposta_salva in q["alternativas"] else None
        ja_confirmada_treino = (not eh_prova_real) and (indice_atual in st.session_state.questoes_confirmadas)

        escolha = st.radio(
            "Selecione sua resposta:",
            q["alternativas"],
            index=indice_opcao,
            disabled=ja_confirmada_treino,
            key=f"radio_{indice_atual}_{id(st.session_state.questoes)}"
        )

        if eh_prova_real:
            if escolha != resposta_salva:
                if escolha is not None:
                    st.session_state.respostas_usuario[indice_atual] = escolha
                    if not st.session_state.cronometro_rodando:
                        st.session_state.cronometro_rodando = True
                        st.session_state.inicio_trecho_atual = time.time()
                    st.rerun()

            col_limpar, _ = st.columns([1, 2])
            if resposta_salva is not None:
                if col_limpar.button("🧹 Limpar Marcação", key=f"limpar_{indice_atual}"):
                    del st.session_state.respostas_usuario[indice_atual]
                    st.rerun()

            st.caption("🔒 Modo Operação Real: navegue pelo Cartão-Resposta Tático e entregue ao concluir.")

        else:
            if not ja_confirmada_treino:
                if st.button("✅ Confirmar Disparo", type="primary"):
                    if escolha is None:
                        st.warning("⚠️ Selecione uma alternativa para confirmar ou use os botões abaixo para avançar.")
                    else:
                        if not st.session_state.cronometro_rodando:
                            st.session_state.cronometro_rodando = True
                            st.session_state.inicio_trecho_atual = time.time()
                        st.session_state.respostas_usuario[indice_atual] = escolha
                        acertou = (escolha[0] == q["correta"])
                        status_cad = registrar_resposta_no_caderno(q, acertou)
                        st.session_state.questoes_confirmadas[indice_atual] = status_cad
                        st.rerun()
            else:
                acertou_q = (resposta_salva[0] == q["correta"])
                status_c = st.session_state.questoes_confirmadas[indice_atual]
                if acertou_q:
                    st.success("✅ Alvo Neutralizado! Resposta Correta!")
                    if status_c == "dominada":
                        st.success("🏆 **Questão Dominada!** Você acertou 2 vezes seguidas e ela saiu do Caderno de Baixas!")
                    elif status_c == "progresso_1_de_2":
                        st.info("🎯 **Progresso (1/2):** Acerte mais 1 vez seguida no próximo treino para eliminá-la!")
                else:
                    st.error(f"❌ Falha no Alvo! A alternativa certa era a letra **{q['correta']}**.")
                    st.warning("📌 Questão registrada no **Caderno de Baixas** (0/2).")

                st.info(f"💡 **Briefing / Resolução:** {q['explicacao']}")

        if "rascunhos" not in st.session_state:
            st.session_state.rascunhos = {}

        tem_rascunho_salvo = bool(st.session_state.rascunhos.get(indice_atual, "").strip())
        titulo_rascunho = "📝 Caderneta de Campanha & Calculadora (com anotações)" if tem_rascunho_salvo else "📝 Caderneta de Campanha & Calculadora"

        with st.expander(titulo_rascunho, expanded=False):
            col_calc1, col_calc2 = st.columns([3, 1.5])
            with col_calc1:
                expr_calc = st.text_input(
                    "Calculadora tática:",
                    placeholder="Ex: (15 * 8) / 2  |  2**5  |  sqrt(144)",
                    key=f"calc_input_{indice_atual}_{id(st.session_state.questoes)}"
                )
            with col_calc2:
                if expr_calc.strip():
                    try:
                        res_calc = calcular_expressao_segura(expr_calc)
                        if isinstance(res_calc, float) and res_calc.is_integer():
                            res_formatado = str(int(res_calc))
                        elif isinstance(res_calc, float):
                            res_formatado = f"{res_calc:.6g}"
                        else:
                            res_formatado = str(res_calc)
                        st.metric("Resultado", res_formatado)
                    except Exception:
                        st.error("Expressão inválida")
                else:
                    st.caption("Suporta `+ - * / ** sqrt()`")

            texto_atual_rascunho = st.session_state.rascunhos.get(indice_atual, "")
            novo_rascunho = st.text_area(
                f"Anotações — Questão {indice_atual + 1}:",
                value=texto_atual_rascunho,
                height=110,
                placeholder="Anote fórmulas, equações ou cálculos...",
                key=f"rascunho_area_{indice_atual}_{id(st.session_state.questoes)}"
            )
            if novo_rascunho != texto_atual_rascunho:
                st.session_state.rascunhos[indice_atual] = novo_rascunho

        st.divider()

        nav1, nav2, nav3 = st.columns([1, 1, 1.4])

        with nav1:
            if st.button("⬅️ Anterior", disabled=(indice_atual == 0), use_container_width=True):
                st.session_state.indice -= 1
                st.rerun()

        with nav2:
            if st.button("Próxima ➡️", disabled=(indice_atual == total_questoes - 1), use_container_width=True):
                st.session_state.indice += 1
                st.rerun()

        with nav3:
            if st.button("🏁 Encerrar Missão", type="primary", use_container_width=True):
                em_branco = total_questoes - len(st.session_state.respostas_usuario)
                if em_branco > 0 and not st.session_state.get("confirmar_entrega_branco", False):
                    st.session_state.confirmar_entrega_branco = True
                    st.rerun()
                else:
                    st.session_state.confirmar_entrega_branco = False
                    finalizar_e_apurar_prova()
                    st.rerun()

        if st.session_state.get("confirmar_entrega_branco", False):
            em_branco = total_questoes - len(st.session_state.respostas_usuario)
            st.warning(
                f"⚠️ Atenção: ainda há **{em_branco}** questão(ões) em branco "
                f"e **{len(st.session_state.marcadas_revisao)}** marcada(s) para revisão."
            )
            c_conf1, c_conf2 = st.columns(2)
            if c_conf1.button("✔️ Encerrar Mesmo Assim", type="primary", use_container_width=True):
                st.session_state.confirmar_entrega_branco = False
                finalizar_e_apurar_prova()
                st.rerun()
            if c_conf2.button("↩️ Voltar ao Campo", use_container_width=True):
                st.session_state.confirmar_entrega_branco = False
                st.rerun()

    # --- TELA DE RELATÓRIO DE COMBATE ---
    else:
        if not st.session_state.get("prova_finalizada", False):
            finalizar_e_apurar_prova()

        if st.session_state.tempo_esgotado:
            st.error("⏰ **TEMPO ESGOTADO!** A operação foi encerrada automaticamente.")
        else:
            st.progress(1.0, text="Missão Concluída!")
            st.balloons()

        percentual = (st.session_state.acertos / total_questoes) * 100
        tempo_total = st.session_state.tempo_final if st.session_state.tempo_final is not None else obter_tempo_decorrido_atual()
        mins_t, segs_t = divmod(tempo_total, 60)
        horas_t, mins_t = divmod(mins_t, 60)
        tempo_formatado = f"{horas_t:02d}:{mins_t:02d}:{segs_t:02d}"

        if eh_prova_real:
            nome_modo = "Operação Real (ESA)"
        elif eh_caderno_erros:
            nome_modo = "Neutralização de Baixas"
        elif eh_recomendado:
            nome_modo = "Missão Recomendada do Dia"
        else:
            nome_modo = "Treino Personalizado"

        if not st.session_state.get("resultado_salvo", False):
            if len(st.session_state.respostas_usuario) > 0:
                desempenho_respondidas = {}
                for idx_r, resp_r in st.session_state.respostas_usuario.items():
                    q_r = st.session_state.questoes[idx_r]
                    m_r = q_r["materia"]
                    if m_r not in desempenho_respondidas:
                        desempenho_respondidas[m_r] = {"acertos": 0, "total": 0}
                    desempenho_respondidas[m_r]["total"] += 1
                    if resp_r[0] == q_r["correta"]:
                        desempenho_respondidas[m_r]["acertos"] += 1

                salvar_resultado_historico({
                    "data": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "modo": nome_modo,
                    "acertos": st.session_state.acertos,
                    "total_questoes": total_questoes,
                    "nota_percentual": round(percentual, 1),
                    "tempo_segundos": tempo_total,
                    "tempo_formatado": tempo_formatado,
                    "por_materia": desempenho_respondidas
                })
                st.session_state.resultado_salvo = True
                st.rerun()

        st.header("🎖️ Relatório de Combate")

        col1, col2, col3 = st.columns(3)
        col1.metric("Aproveitamento", f"{percentual:.1f}%")
        col2.metric("Alvos Acertados", f"{st.session_state.acertos} / {total_questoes}")
        col3.metric("Tempo Total", tempo_formatado)

        if st.session_state.desempenho:
            col_esq, col_dir = st.columns(2)

            with col_esq:
                st.subheader("Por Matéria")
                for mat, dados in st.session_state.desempenho.items():
                    pct_mat = (dados["acertos"] / dados["total"]) * 100
                    st.write(f"**{mat}:** {dados['acertos']}/{dados['total']} ({pct_mat:.0f}%)")
                    st.progress(dados["acertos"] / dados["total"])

            with col_dir:
                st.subheader("Por Nível")
                for niv in NIVEIS_ORDEM:
                    if niv in st.session_state.desempenho_nivel:
                        dados = st.session_state.desempenho_nivel[niv]
                        pct_niv = (dados["acertos"] / dados["total"]) * 100
                        st.write(f"**{ICONES_NIVEL[niv]}:** {dados['acertos']}/{dados['total']} ({pct_niv:.0f}%)")
                        st.progress(dados["acertos"] / dados["total"])

        st.divider()
        st.subheader("📝 Revisão de Erros e Questões em Branco")

        if st.session_state.erros:
            st.write(f"Você teve **{len(st.session_state.erros)}** falha(s) ou questão(ões) em branco:")

            texto_relatorio_erros = montar_texto_erros_sessao(
                st.session_state.erros,
                nome_modo,
                percentual,
                st.session_state.acertos,
                total_questoes,
                tempo_formatado
            )
            pdf_relatorio_erros = gerar_pdf_nativo(texto_relatorio_erros)
            carimbo_data = datetime.now().strftime("%Y%m%d_%H%M")

            col_exp1, col_exp2 = st.columns(2)
            with col_exp1:
                st.download_button(
                    label="📄 Baixar Relatório (.TXT)",
                    data=texto_relatorio_erros.encode("utf-8"),
                    file_name=f"relatorio_esa_{carimbo_data}.txt",
                    mime="text/plain",
                    use_container_width=True
                )
            with col_exp2:
                st.download_button(
                    label="📕 Baixar Relatório (.PDF)",
                    data=pdf_relatorio_erros,
                    file_name=f"relatorio_esa_{carimbo_data}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )

            for erro in st.session_state.erros:
                titulo_erro = f"❌ Questão {erro['numero']} — {erro['materia']} ({normalizar_nivel(erro['nivel'])})"
                with st.expander(titulo_erro, expanded=True):
                    st.markdown(f"**Enunciado:** {erro['pergunta']}")
                    st.error(f"**Sua resposta:** {erro['sua_resposta']}")
                    st.success(f"**Resposta correta:** {erro['correta']}")
                    st.info(f"💡 **Briefing:** {erro['explicacao']}")
        elif st.session_state.acertos > 0:
            st.success("🏆 Missão Perfeita! Você gabaritou esta operação sem nenhuma baixa!")

        st.divider()
        if eh_prova_real:
            if st.button("🔄 Realizar Nova Operação Real (ESA)", type="primary"):
                iniciar_prova_real()
                st.rerun()
        elif eh_caderno_erros:
            if len(carregar_caderno_erros()) > 0:
                if st.button("🧠 Continuar Neutralizando Erros", type="primary"):
                    iniciar_treino_caderno_erros()
                    st.rerun()
            else:
                st.success("🎉 Todas as pendências do Caderno de Baixas foram eliminadas!")
        elif eh_recomendado:
            if st.button("🎯 Gerar Nova Missão Recomendada", type="primary"):
                _, plano_atualizado = gerar_plano_estudos_inteligente(
                    carregar_historico(), carregar_caderno_erros(), materias_disponiveis, meta_dia_valor
                )
                iniciar_treino_recomendado(plano_atualizado)
                st.rerun()
        else:
            if st.button("🔄 Refazer Mesma Operação", type="primary"):
                materias_atuais = list(set(q["materia"] for q in st.session_state.questoes))
                niveis_atuais = list(set(normalizar_nivel(q["nivel"]) for q in st.session_state.questoes))
                tempo_min = max(1, st.session_state.tempo_limite_seg // 60)
                iniciar_novo_simulado(materias_atuais, niveis_atuais, total_questoes, tempo_min, True, iniciar_cronometro_agora=True)
                st.rerun()

# ------------------------------------------------------------------------------
# ABA 2: CADERNO DE BAIXAS (REPETIÇÃO ESPAÇADA)
# ------------------------------------------------------------------------------
with aba_caderno:
    st.header("🧠 Caderno de Baixas & Revisão Tática")
    st.markdown(
        "Toda questão errada fica registrada neste caderno. "
        "Para neutralizá-la definitivamente, acerte-a **2 vezes seguidas**."
    )

    caderno = carregar_caderno_erros()

    if not caderno:
        st.success("🏆 Caderno limpo! Nenhuma questão pendente de revisão.")
    else:
        lista_caderno = list(caderno.values())
        lista_caderno.sort(key=lambda x: (x["acertos_seguidos"], -x["vezes_errada"]))

        c1, c2, c3 = st.columns(3)
        c1.metric("Pendentes", len(lista_caderno))
        quase_dominadas = sum(1 for x in lista_caderno if x["acertos_seguidos"] == 1)
        c2.metric("Quase Dominadas (1/2)", quase_dominadas)
        total_reincidencias = sum(x["vezes_errada"] for x in lista_caderno)
        c3.metric("Erros Acumulados", total_reincidencias)

        if st.button(f"🚀 Iniciar Treino Focado nos {len(lista_caderno)} Alvos", type="primary", use_container_width=True):
            iniciar_treino_caderno_erros()
            st.rerun()

        texto_caderno_exp = montar_texto_caderno_completo(lista_caderno)
        pdf_caderno_exp = gerar_pdf_nativo(texto_caderno_exp)
        data_hoje_arq = datetime.now().strftime("%Y%m%d")

        col_cad_exp1, col_cad_exp2 = st.columns(2)
        with col_cad_exp1:
            st.download_button(
                label="📄 Exportar Caderno (.TXT)",
                data=texto_caderno_exp.encode("utf-8"),
                file_name=f"caderno_esa_{data_hoje_arq}.txt",
                mime="text/plain",
                use_container_width=True
            )
        with col_cad_exp2:
            st.download_button(
                label="📕 Exportar Caderno (.PDF)",
                data=pdf_caderno_exp,
                file_name=f"caderno_esa_{data_hoje_arq}.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        st.divider()

        materias_no_caderno = sorted(list(set(x["materia"] for x in lista_caderno)))
        filtro_mat_caderno = st.multiselect(
            "Filtrar visualização por matéria:",
            options=materias_no_caderno,
            default=materias_no_caderno
        )

        for item in lista_caderno:
            if item["materia"] not in filtro_mat_caderno:
                continue

            status_badge = "🟡 1/2 acertos" if item["acertos_seguidos"] == 1 else "🔴 0/2 acertos"
            titulo_card = f"{status_badge} | {item['materia']} ({normalizar_nivel(item['nivel'])}) — Errada {item['vezes_errada']}x"

            with st.expander(titulo_card):
                st.markdown(f"**Enunciado:** {item['pergunta']}")
                for alt in item["alternativas"]:
                    if alt.startswith(item["correta"]):
                        st.success(f"✅ {alt}")
                    else:
                        st.write(f"• {alt}")
                st.info(f"💡 **Briefing:** {item['explicacao']}")
                st.caption(f"Último registro em: {item['ultimo_erro']}")

        st.divider()
        with st.expander("🗑️ Gerenciar Caderno"):
            st.warning("Esta ação apaga todas as questões salvas no arquivo caderno_erros.json.")
            if st.button("🗑️ Zerar Caderno de Baixas"):
                limpar_caderno_erros()
                st.rerun()

# ------------------------------------------------------------------------------
# ABA 3: RADAR TÁTICO E EVOLUÇÃO
# ------------------------------------------------------------------------------
with aba_evolucao:
    st.header("📡 Radar Tático (Diagnóstico de Vulnerabilidades)")
    st.markdown(
        "O sistema analisa seu histórico e seu Caderno de Baixas para priorizar as frentes com menor taxa de acerto."
    )

    if ranking_fraquezas:
        tabela_prioridades = []
        for idx_p, r_item in enumerate(ranking_fraquezas, start=1):
            if r_item["taxa"] < 0:
                status_dom = "⚪ Setor não explorado"
                aproveitamento_str = "—"
            elif r_item["taxa"] < 60:
                status_dom = "🔴 Crítico (Prioridade Máxima)"
                aproveitamento_str = f"{r_item['taxa']:.1f}% ({r_item['acertos']}/{r_item['total']})"
            elif r_item["taxa"] < 80:
                status_dom = "🟡 Em Consolidação"
                aproveitamento_str = f"{r_item['taxa']:.1f}% ({r_item['acertos']}/{r_item['total']})"
            else:
                status_dom = "🟢 Setor Dominado"
                aproveitamento_str = f"{r_item['taxa']:.1f}% ({r_item['acertos']}/{r_item['total']})"

            tabela_prioridades.append({
                "Prioridade": f"#{idx_p}",
                "Matéria": r_item["materia"],
                "Aproveitamento": aproveitamento_str,
                "Erros Pendentes": r_item["pendentes"],
                "Status": status_dom
            })
        st.dataframe(tabela_prioridades, use_container_width=True, hide_index=True)

        if plano_dia_inteligente:
            with st.container(border=True):
                st.subheader(f"📋 Ordem de Missão Sugerida ({meta_dia_valor} questões)")
                for p in plano_dia_inteligente:
                    niveis_str = " + ".join(p["niveis"])
                    st.write(f"• **{p['qtd']} questões de {p['materia']}** — Foco nos níveis: *{niveis_str}*")

                if st.button("🎯 Iniciar Missão Recomendada Agora", type="primary", use_container_width=True, key="btn_rec_aba3"):
                    iniciar_treino_recomendado(plano_dia_inteligente)
                    st.rerun()

    st.divider()
    st.header("📈 Histórico de Operações")
    historico = historico_geral

    if not historico:
        st.info("📭 Nenhuma operação concluída ainda. Finalize um simulado para acompanhar sua evolução!")
    else:
        total_simulados = len(historico)
        media_geral = sum(item["nota_percentual"] for item in historico) / total_simulados
        melhor_nota = max(item["nota_percentual"] for item in historico)
        total_q_resolvidas = sum(item["total_questoes"] for item in historico)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Operações", total_simulados)
        m2.metric("Média Geral", f"{media_geral:.1f}%")
        m3.metric("Melhor Nota", f"{melhor_nota:.1f}%")
        m4.metric("Questões Feitas", total_q_resolvidas)

        st.divider()

        st.subheader("📉 Evolução da Nota (%) por Operação")
        dados_grafico_linha = {
            f"#{i + 1} ({item['data'][:5]})": item["nota_percentual"]
            for i, item in enumerate(historico)
        }
        st.line_chart(dados_grafico_linha)

        st.subheader("📊 Aproveitamento Acumulado por Matéria (%)")
        acumulado_materias = {}
        for item in historico:
            for mat, dados_mat in item.get("por_materia", {}).items():
                if mat not in acumulado_materias:
                    acumulado_materias[mat] = {"acertos": 0, "total": 0}
                acumulado_materias[mat]["acertos"] += dados_mat["acertos"]
                acumulado_materias[mat]["total"] += dados_mat["total"]

        if acumulado_materias:
            dados_barras = {
                mat: round((d["acertos"] / d["total"]) * 100, 1)
                for mat, d in acumulado_materias.items()
                if d["total"] > 0
            }
            st.bar_chart(dados_barras)

        st.divider()

        st.subheader("🗂️ Registro Completo de Operações")
        tabela_historico = []
        for idx, item in enumerate(reversed(historico), start=1):
            numero_real = total_simulados - idx + 1
            tabela_historico.append({
                "Operação": f"#{numero_real}",
                "Data / Hora": item["data"],
                "Modo": item["modo"],
                "Acertos": f"{item['acertos']} / {item['total_questoes']}",
                "Nota": f"{item['nota_percentual']}%",
                "Tempo": item["tempo_formatado"]
            })
        st.dataframe(tabela_historico, use_container_width=True, hide_index=True)

        st.divider()
        with st.expander("🗑️ Gerenciar Histórico"):
            st.warning("Atenção: esta ação apaga permanentemente todos os registros do arquivo historico.json.")
            if st.button("🗑️ Limpar Todo o Histórico", type="secondary"):
                limpar_historico()
                st.rerun()

# ------------------------------------------------------------------------------
# ABA 4: ARSENAL E IMPORTAÇÃO EM LOTE DE QUESTÕES
# ------------------------------------------------------------------------------
with aba_editor:
    st.header("📥 Abastecimento Rápido em Lote (JSON)")
    st.markdown(
        "Cole um pacote JSON com várias questões (ou envie um arquivo `.json`) para adicionar tudo de uma vez ao **`questoes.json`**, "
        "filtrando duplicadas automaticamente."
    )

    modo_lote_colar, modo_lote_arquivo = st.tabs(["📋 Colar Texto JSON", "📂 Enviar Arquivo .json"])

    with modo_lote_colar:
        texto_lote = st.text_area(
            "Cole aqui o bloco JSON das questões:",
            height=180,
            placeholder='[\n    {\n        "materia": "Matemática",\n        "nivel": "Básico",\n        "pergunta": "Quanto é $2 + 2$?",\n        "alternativas": ["A) 3", "B) 4", "C) 5", "D) 6", "E) 7"],\n        "correta": "B",\n        "explicacao": "2 + 2 = 4."\n    }\n]',
            key="input_lote_json"
        )
        if st.button("⚡ Importar Pacote JSON", type="primary", use_container_width=True):
            sucesso, mensagem, qtd_add, qtd_dup = processar_e_importar_lote(texto_lote, banco_completo)
            if not sucesso:
                st.error(f"❌ {mensagem}")
            else:
                if qtd_add > 0:
                    st.success(f"✅ **{qtd_add}** nova(s) questão(ões) importada(s)! ({qtd_dup} duplicada(s) ignorada(s)).")
                    time.sleep(1.0)
                    st.rerun()
                else:
                    st.warning(f"⚠️ Nenhuma questão nova adicionada: todas as **{qtd_dup}** questões já existiam no banco.")

    with modo_lote_arquivo:
        arquivo_json_up = st.file_uploader("Selecione um arquivo .json com questões:", type=["json"])
        if arquivo_json_up is not None:
            if st.button("📤 Importar do Arquivo Enviado", type="primary", use_container_width=True):
                conteudo_arq = arquivo_json_up.read().decode("utf-8")
                sucesso, mensagem, qtd_add, qtd_dup = processar_e_importar_lote(conteudo_arq, banco_completo)
                if not sucesso:
                    st.error(f"❌ {mensagem}")
                else:
                    if qtd_add > 0:
                        st.success(f"✅ **{qtd_add}** nova(s) questão(ões) importada(s)! ({qtd_dup} duplicada(s) ignorada(s)).")
                        time.sleep(1.0)
                        st.rerun()
                    else:
                        st.warning(f"⚠️ Todas as **{qtd_dup}** questões desse arquivo já estão no arsenal.")

    st.divider()

    st.header("➕ Adicionar Questão Individual")

    with st.form("form_nova_questao", clear_on_submit=True):
        col_f1, col_f2 = st.columns(2)

        with col_f1:
            opcoes_mat = materias_disponiveis + ["+ Nova Matéria..."]
            mat_selecionada = st.selectbox("Matéria:", options=opcoes_mat)
            nova_mat_digitada = st.text_input("Se escolheu 'Nova Matéria', digite o nome:")

        with col_f2:
            nivel_selecionado = st.selectbox("Nível de Dificuldade:", options=NIVEIS_ORDEM, index=0)
            correta_selecionada = st.selectbox("Alternativa Correta:", options=["A", "B", "C", "D", "E"])

        enunciado_input = st.text_area(
            "Enunciado da Questão (aceita fórmulas LaTeX entre $ ... $):",
            placeholder="Ex: Qual é o valor de $x$ na equação $2x + 6 = 14$?",
            height=100
        )

        st.markdown("**Alternativas:**")
        alt_a = st.text_input("Alternativa A:", placeholder="Digite o texto da letra A")
        alt_b = st.text_input("Alternativa B:", placeholder="Digite o texto da letra B")
        alt_c = st.text_input("Alternativa C:", placeholder="Digite o texto da letra C")
        alt_d = st.text_input("Alternativa D:", placeholder="Digite o texto da letra D")
        alt_e = st.text_input("Alternativa E:", placeholder="Digite o texto da letra E")

        explicacao_input = st.text_area(
            "Briefing / Resolução Comentada:",
            placeholder="Explique o passo a passo da resposta correta...",
            height=90
        )

        enviou = st.form_submit_button("💾 Salvar Questão Individual", use_container_width=True)

        if enviou:
            materia_final = nova_mat_digitada.strip() if mat_selecionada == "+ Nova Matéria..." else mat_selecionada

            def limpar_prefixo(texto, letra):
                t = texto.strip()
                for pref in [f"{letra})", f"{letra}.", f"{letra} -", f"{letra.lower()})"]:
                    if t.startswith(pref):
                        t = t[len(pref):].strip()
                return f"{letra}) {t}"

            campos_obrigatorios = [
                materia_final,
                enunciado_input.strip(),
                alt_a.strip(),
                alt_b.strip(),
                alt_c.strip(),
                alt_d.strip(),
                alt_e.strip(),
                explicacao_input.strip()
            ]

            if any(not c for c in campos_obrigatorios):
                st.error("⚠️ Preencha todos os campos antes de salvar.")
            else:
                nova_questao = {
                    "materia": materia_final,
                    "nivel": nivel_selecionado,
                    "pergunta": enunciado_input.strip(),
                    "alternativas": [
                        limpar_prefixo(alt_a, "A"),
                        limpar_prefixo(alt_b, "B"),
                        limpar_prefixo(alt_c, "C"),
                        limpar_prefixo(alt_d, "D"),
                        limpar_prefixo(alt_e, "E")
                    ],
                    "correta": correta_selecionada,
                    "explicacao": explicacao_input.strip()
                }
                novo_id = gerar_id_questao(nova_questao)

                if any(q.get("id") == novo_id for q in banco_completo):
                    st.warning("⚠️ Já existe uma questão idêntica cadastrada nessa matéria!")
                else:
                    banco_atualizado = list(banco_completo)
                    banco_atualizado.append(nova_questao)
                    salvar_banco_questoes(banco_atualizado)
                    st.success("✅ Questão salva com sucesso no arsenal!")
                    time.sleep(0.8)
                    st.rerun()

    st.divider()

    st.subheader("🗂️ Consultar ou Excluir Questões Existentes")

    col_busca1, col_busca2 = st.columns([2, 1])
    with col_busca1:
        termo_busca = st.text_input("Buscar por palavra-chave:", placeholder="Ex: logaritmo, Vargas, crase...")
    with col_busca2:
        filtro_mat_editor = st.selectbox("Filtrar matéria:", options=["Todas"] + materias_disponiveis)

    questoes_filtradas_editor = [
        (idx, q) for idx, q in enumerate(banco_completo)
        if (filtro_mat_editor == "Todas" or q["materia"] == filtro_mat_editor)
        and (not termo_busca.strip() or termo_busca.strip().lower() in q["pergunta"].lower())
    ]

    st.caption(f"Exibindo **{len(questoes_filtradas_editor)}** de **{len(banco_completo)}** questões no arsenal.")

    for idx_real, q_item in questoes_filtradas_editor[:30]:
        resumo_pergunta = q_item["pergunta"][:75] + ("..." if len(q_item["pergunta"]) > 75 else "")
        with st.expander(f"#{idx_real + 1} | {q_item['materia']} ({normalizar_nivel(q_item['nivel'])}) — {resumo_pergunta}"):
            st.markdown(f"**Enunciado:** {q_item['pergunta']}")
            for alt in q_item["alternativas"]:
                if alt.startswith(q_item["correta"]):
                    st.success(f"✅ {alt}")
                else:
                    st.write(f"• {alt}")
            st.info(f"💡 **Briefing:** {q_item['explicacao']}")

            if st.button("🗑️ Excluir esta questão", key=f"del_q_{q_item['id']}_{idx_real}"):
                novo_banco = [q for i, q in enumerate(banco_completo) if i != idx_real]
                salvar_banco_questoes(novo_banco)
                st.success("Questão removida!")
                time.sleep(0.5)
                st.rerun()

    if len(questoes_filtradas_editor) > 30:
        st.info("ℹ️ Mostrando as primeiras 30 questões encontradas. Use a barra de busca acima para filtrar.")

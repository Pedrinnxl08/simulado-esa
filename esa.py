# ==============================================================================
# 1. IMPORTAÇÃO DAS BIBLIOTECAS
# ==============================================================================
import streamlit as st                  # Biblioteca principal para criar a interface web
import random                           # Biblioteca nativa para embaralhar a ordem das questões
import json                             # Biblioteca nativa para ler/gravar arquivos JSON
import os                               # Biblioteca nativa para localizar arquivos e verificar modificações
import time                             # Biblioteca nativa para medir o tempo e controlar o cronômetro
import hashlib                          # Biblioteca nativa para gerar ID único para cada questão
import math                             # Biblioteca nativa para funções matemáticas da calculadora
import ast                              # Biblioteca nativa para avaliar expressões matemáticas com segurança
import operator                         # Biblioteca nativa para operadores matemáticos da calculadora
import textwrap                         # Biblioteca nativa para quebrar linhas longas na geração de PDF
from datetime import datetime, timedelta # Bibliotecas nativas para datas e cálculo de ofensiva (streak)

# ==============================================================================
# 2. CONFIGURAÇÃO INICIAL DA PÁGINA
# ==============================================================================
st.set_page_config(page_title="Simulado ESA", page_icon="🪖", layout="centered")

NIVEIS_ORDEM = ["Iniciante", "Intermediário", "Avançado"]
ICONES_NIVEL = {
    "Iniciante": "🟢 Iniciante",
    "Intermediário": "🟡 Intermediário",
    "Avançado": "🔴 Avançado"
}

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
# 3. CALCULADORA SEGURA, EXPORTADOR (TXT/PDF) E FUNÇÕES DE DADOS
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

def calcular_expressao_segura(expressao):
    """Avalia expressões matemáticas sem usar eval() inseguro."""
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

# --- GERADOR NATIVO DE TXT E PDF (SEM BIBLIOTECAS EXTERNAS) ---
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

    objetos = []
    objetos.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objetos.append(b"")
    objetos.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n")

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

        rodape = f"--- Pagina {idx_pag} de {len(paginas)} | Simulado Preparatorio ESA ---".encode("cp1252", errors="replace")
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
        f"RELATORIO DE REVISAO DE ERROS - {titulo_sessao.upper()}",
        f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"Desempenho: {acertos}/{total_q} acertos ({nota_pct:.1f}%) | Tempo: {tempo_fmt}",
        "======================================================================",
        ""
    ]
    for idx, erro in enumerate(erros, start=1):
        linhas.extend([
            f"[{idx}] QUESTAO {erro['numero']} | {erro['materia']} ({erro['nivel']})",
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
        "CADERNO DE ERROS INTELIGENTE - CONCURSO ESA",
        f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Total pendente: {len(lista_caderno)} questoes",
        "Regra de dominio: acertar 2 vezes seguidas para remover do caderno.",
        "======================================================================",
        ""
    ]
    for idx, item in enumerate(lista_caderno, start=1):
        linhas.append(
            f"[{idx}] {item['materia']} ({item['nivel']}) | Progresso: {item['acertos_seguidos']}/2 | Errada {item['vezes_errada']}x"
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
            if "nivel" not in q or q["nivel"] not in NIVEIS_ORDEM:
                q["nivel"] = "Intermediário"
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
            "nivel": q["nivel"],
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

        nivel_norm = str(item.get("nivel", "Intermediário")).strip()
        if nivel_norm not in NIVEIS_ORDEM:
            nivel_norm = "Intermediário"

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

# --- MOTOR DO CRONOGRAMA INTELIGENTE (DIAGNÓSTICO DE FRAQUEZAS) ---
def gerar_plano_estudos_inteligente(historico, caderno, materias_banco, meta_diaria):
    """
    Analisa o aproveitamento acumulado por matéria + pendências no caderno de erros
    e monta um plano diário focado nas matérias mais fracas ou ainda não praticadas.
    """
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
        if s["total"] > 0:
            taxa = (s["acertos"] / s["total"]) * 100
        else:
            taxa = -1.0  # Indica matéria ainda nunca praticada
        ranking.append({
            "materia": mat,
            "taxa": taxa,
            "acertos": s["acertos"],
            "total": s["total"],
            "pendentes": s["pendentes_caderno"]
        })

    # Ordena: matérias nunca praticadas (-1) e menores taxas primeiro; desempate por maior nº de erros no caderno
    ranking.sort(key=lambda x: (x["taxa"], -x["pendentes"]))

    alvo_total = max(5, min(50, int(meta_diaria)))
    plano_distribuicao = []

    if len(ranking) == 1:
        r0 = ranking[0]
        niveis = ["Iniciante", "Intermediário"] if r0["taxa"] < 65 else ["Intermediário", "Avançado"]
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
            niveis = ["Iniciante", "Intermediário"] if r["taxa"] < 65 else ["Intermediário", "Avançado"]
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
            niveis = ["Iniciante", "Intermediário"] if r["taxa"] < 65 else ["Intermediário", "Avançado"]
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
            return json.load(arquivo)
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
                "nivel": questao["nivel"],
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
# 4. FUNÇÕES PARA INICIAR E APURAR O SIMULADO
# ==============================================================================
def resetar_estado_prova(selecionadas, tempo_minutos, modo_prova_real=False, modo_caderno_erros=False, modo_recomendado=False):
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
    st.session_state.inicio_prova = time.time()
    st.session_state.tempo_esgotado = False
    st.session_state.tempo_final = None
    st.session_state.modo_prova_real = modo_prova_real
    st.session_state.modo_caderno_erros = modo_caderno_erros
    st.session_state.modo_recomendado = modo_recomendado
    st.session_state.resultado_salvo = False

def finalizar_e_apurar_prova():
    if st.session_state.get("prova_finalizada", False):
        return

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
        nivel = q["nivel"]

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
    if st.session_state.tempo_final is None:
        st.session_state.tempo_final = int(time.time() - st.session_state.inicio_prova)

def iniciar_novo_simulado(materias_selecionadas, niveis_selecionados, qtd_questoes, tempo_minutos, modo_progressivo):
    filtradas = [
        q for q in banco_completo
        if q["materia"] in materias_selecionadas and q["nivel"] in niveis_selecionados
    ]
    random.shuffle(filtradas)
    selecionadas = filtradas[:qtd_questoes]

    if modo_progressivo:
        selecionadas.sort(key=lambda q: NIVEIS_ORDEM.index(q["nivel"]))

    resetar_estado_prova(selecionadas, tempo_minutos, modo_prova_real=False, modo_caderno_erros=False)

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

    resetar_estado_prova(selecionadas, tempo_minutos=240, modo_prova_real=True, modo_caderno_erros=False)

def iniciar_treino_caderno_erros():
    caderno = carregar_caderno_erros()
    lista_erros = list(caderno.values())
    random.shuffle(lista_erros)
    lista_erros.sort(key=lambda item: (item["acertos_seguidos"], -item["vezes_errada"]))
    tempo_min = max(3, len(lista_erros) * 3)
    resetar_estado_prova(lista_erros, tempo_minutos=tempo_min, modo_prova_real=False, modo_caderno_erros=True)

def iniciar_treino_recomendado(plano_distribuicao):
    """Monta automaticamente um simulado com base na recomendação inteligente do dia."""
    selecionadas = []
    usadas_ids = set()

    for item_plano in plano_distribuicao:
        mat = item_plano["materia"]
        qtd_alvo = item_plano["qtd"]
        niveis_alvo = item_plano["niveis"]

        # Prioriza os níveis recomendados para a matéria
        pool_ideal = [q for q in banco_completo if q["materia"] == mat and q["nivel"] in niveis_alvo]
        random.shuffle(pool_ideal)
        escolhidas = pool_ideal[:qtd_alvo]

        # Se faltar questão nesse nível, completa com qualquer nível da mesma matéria
        if len(escolhidas) < qtd_alvo:
            ids_temp = {q["id"] for q in escolhidas}
            pool_extra = [q for q in banco_completo if q["materia"] == mat and q["id"] not in ids_temp]
            random.shuffle(pool_extra)
            escolhidas.extend(pool_extra[:qtd_alvo - len(escolhidas)])

        for q in escolhidas:
            if q["id"] not in usadas_ids:
                selecionadas.append(q)
                usadas_ids.add(q["id"])

    selecionadas.sort(key=lambda q: NIVEIS_ORDEM.index(q["nivel"]))
    tempo_min = max(5, len(selecionadas) * 3)
    resetar_estado_prova(
        selecionadas,
        tempo_minutos=tempo_min,
        modo_prova_real=False,
        modo_caderno_erros=False,
        modo_recomendado=True
    )

if "questoes" not in st.session_state:
    iniciar_novo_simulado(
        materias_disponiveis,
        NIVEIS_ORDEM,
        min(10, len(banco_completo)),
        min(10, len(banco_completo)) * 3,
        modo_progressivo=True
    )

# ==============================================================================
# 5. FRAGMENTO DO CRONÔMETRO EM TEMPO REAL
# ==============================================================================
@st.fragment(run_every=1)
def exibir_cronometro():
    total_q = len(st.session_state.questoes)
    if total_q == 0:
        return

    if st.session_state.get("prova_finalizada", False) or st.session_state.tempo_esgotado:
        if st.session_state.tempo_final is None:
            st.session_state.tempo_final = int(time.time() - st.session_state.inicio_prova)
        mins, segs = divmod(st.session_state.tempo_final, 60)
        horas, mins = divmod(mins, 60)
        st.metric("⏱️ Tempo Gasto", f"{horas:02d}:{mins:02d}:{segs:02d}")
        return

    decorrido = int(time.time() - st.session_state.inicio_prova)
    restante = st.session_state.tempo_limite_seg - decorrido

    if restante <= 0:
        st.session_state.tempo_esgotado = True
        st.session_state.tempo_final = st.session_state.tempo_limite_seg
        finalizar_e_apurar_prova()
        st.rerun()
    else:
        mins, segs = divmod(restante, 60)
        horas, mins = divmod(mins, 60)
        st.metric("⏳ Tempo Restante", f"{horas:02d}:{mins:02d}:{segs:02d}")
        if restante <= 60:
            st.error("⚠️ Menos de 1 minuto!")

# ==============================================================================
# 6. BARRA LATERAL (CARTÃO-RESPOSTA, METAS, EDITAL, PROVA REAL E FILTROS)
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
        st.header("🗺️ Cartão-Resposta")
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

        st.caption("Legenda: 🔵 Atual | 🚩 Revisar | `1A` Respondida | `1` Em branco")

    st.divider()
    st.header("🎯 Meta Diária")
    nova_meta = st.number_input(
        "Questões por dia:",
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
    st.header("📄 Material Oficial")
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
        st.info("💡 Para ativar o download, salve o PDF como **edital_esa.pdf** na pasta do app.")

    st.divider()
    st.header("🎖️ Simulado Oficial")
    if st.button(
        "🎖️ Iniciar Prova Real (ESA)",
        type="primary",
        use_container_width=True,
        help="50 questões nos moldes da ESA, 4h de duração e gabarito revelado somente no final."
    ):
        iniciar_prova_real()
        st.rerun()

    st.divider()
    st.header("🧠 Caderno de Erros")
    st.metric("Questões Pendentes", f"{qtd_pendentes_caderno} questões")
    if qtd_pendentes_caderno > 0:
        if st.button(
            f"🧠 Treinar Meus Erros ({qtd_pendentes_caderno})",
            use_container_width=True
        ):
            iniciar_treino_caderno_erros()
            st.rerun()
    else:
        st.caption("✅ Nenhuma questão pendente no caderno de erros!")

    st.divider()
    st.header("📚 Banco de Questões")
    total_banco = len(banco_completo)
    st.metric("Total Armazenado", f"{total_banco} questões")

    with st.expander("📊 Ver contagem detalhada"):
        st.markdown("**Por Matéria:**")
        for mat in materias_disponiveis:
            qtd_mat = sum(1 for q in banco_completo if q["materia"] == mat)
            st.write(f"• {mat}: **{qtd_mat}**")

        st.markdown("**Por Nível:**")
        for niv in NIVEIS_ORDEM:
            qtd_niv = sum(1 for q in banco_completo if q["nivel"] == niv)
            st.write(f"• {ICONES_NIVEL[niv]}: **{qtd_niv}**")

    if st.button("🔄 Sincronizar Banco", use_container_width=True):
        st.rerun()

    st.divider()
    st.header("⚙️ Treino Personalizado")

    materias_escolhidas = st.multiselect(
        "Escolha as matérias:",
        options=materias_disponiveis,
        default=materias_disponiveis,
        placeholder="Selecione pelo menos uma..."
    )

    niveis_disponiveis = [n for n in NIVEIS_ORDEM if any(q["nivel"] == n for q in banco_completo)]
    niveis_escolhidos = st.multiselect(
        "Nível de dificuldade:",
        options=niveis_disponiveis,
        default=niveis_disponiveis,
        placeholder="Selecione pelo menos um nível..."
    )

    modo_escada = st.checkbox(
        "📈 Modo Progressivo (Iniciante → Avançado)",
        value=True
    )

    total_disponivel = len([
        q for q in banco_completo
        if q["materia"] in materias_escolhidas and q["nivel"] in niveis_escolhidos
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
            "Tempo de prova (minutos):",
            min_value=1,
            max_value=300,
            value=qtd_escolhida * 3,
            step=1
        )

        if st.button("🚀 Iniciar Treino com Filtros", use_container_width=True):
            iniciar_novo_simulado(
                materias_escolhidas,
                niveis_escolhidos,
                qtd_escolhida,
                tempo_escolhido,
                modo_escada
            )
            st.rerun()
    else:
        st.warning("⚠️ Nenhuma questão encontrada com essa combinação de matéria e nível.")

# ==============================================================================
# 7. ÁREA PRINCIPAL: PAINEL DE METAS / CRONOGRAMA INTELIGENTE + 4 ABAS
# ==============================================================================
eh_prova_real = st.session_state.get("modo_prova_real", False)
eh_caderno_erros = st.session_state.get("modo_caderno_erros", False)
eh_recomendado = st.session_state.get("modo_recomendado", False)

if eh_prova_real:
    st.title("🎖️ Prova Real - Concurso ESA")
elif eh_caderno_erros:
    st.title("🧠 Revisão Inteligente - Caderno de Erros")
elif eh_recomendado:
    st.title("🎯 Treino Inteligente - Foco nas Fraquezas")
else:
    st.title("🪖 Simulado Preparatório - ESA")

historico_geral = carregar_historico()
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
            st.markdown(f"🎯 **Meta Diária Concluída!** ({feitas_hoje}/{meta_dia_valor} questões hoje)")
        else:
            st.markdown(f"🎯 **Meta de Hoje:** {feitas_hoje} / {meta_dia_valor} questões *(faltam {faltam_hoje})*")
        st.progress(min(1.0, feitas_hoje / meta_dia_valor))

    with col_m2:
        sufixo_dia = "dia" if ofensiva_atual == 1 else "dias"
        st.metric("🔥 Ofensiva Atual", f"{ofensiva_atual} {sufixo_dia}")

    with col_m3:
        sufixo_rec = "dia" if recorde_ofensiva == 1 else "dias"
        st.metric("🏆 Recorde", f"{recorde_ofensiva} {sufixo_rec}")

    # --- RESUMO RÁPIDO DO TREINO RECOMENDADO DO DIA ---
    if plano_dia_inteligente:
        resumo_itens = []
        for p in plano_dia_inteligente:
            status_txt = "nova" if p["taxa"] < 0 else f"{p['taxa']:.0f}%"
            resumo_itens.append(f"**{p['qtd']}x {p['materia']}** ({status_txt})")

        st.divider()
        col_rec_txt, col_rec_btn = st.columns([2.2, 1.3])
        with col_rec_txt:
            st.caption("🧭 **Recomendação Inteligente do Dia (baseada nas suas fraquezas):**")
            st.markdown(" • ".join(resumo_itens))
        with col_rec_btn:
            if st.button("🎯 Iniciar Treino Recomendado", type="primary", use_container_width=True):
                iniciar_treino_recomendado(plano_dia_inteligente)
                st.rerun()

aba_simulado, aba_caderno, aba_evolucao, aba_editor = st.tabs([
    "📝 Simulado Atual",
    f"🧠 Caderno de Erros ({qtd_pendentes_caderno})",
    "📈 Histórico e Evolução",
    "➕ Gerenciar Questões"
])

# ------------------------------------------------------------------------------
# ABA 1: EXECUÇÃO DO SIMULADO
# ------------------------------------------------------------------------------
with aba_simulado:
    indice_atual = st.session_state.indice

    if total_questoes == 0:
        st.info("👈 Configure as matérias na barra lateral, inicie a Prova Real ou treine seu Caderno de Erros.")

    elif not st.session_state.get("prova_finalizada", False) and not st.session_state.tempo_esgotado:
        q = st.session_state.questoes[indice_atual]
        qtd_respondidas = len(st.session_state.respostas_usuario)

        st.progress(
            qtd_respondidas / total_questoes,
            text=f"Visualizando Questão {indice_atual + 1} de {total_questoes} | Respondidas: {qtd_respondidas}/{total_questoes}"
        )

        col_mat, col_niv, col_flag = st.columns([3, 1.5, 1.5])
        col_mat.subheader(f"Questão {indice_atual + 1} — {q['materia']}")

        if not eh_prova_real:
            col_niv.markdown(f"#### {ICONES_NIVEL.get(q['nivel'], q['nivel'])}")

        ja_marcada = indice_atual in st.session_state.marcadas_revisao
        texto_flag = "🚩 Marcada" if ja_marcada else "🏳️ Revisar"
        if col_flag.button(texto_flag, key=f"flag_btn_{indice_atual}", use_container_width=True, help="Destaca esta questão no Cartão-Resposta para revisar antes de entregar."):
            if ja_marcada:
                st.session_state.marcadas_revisao.remove(indice_atual)
            else:
                st.session_state.marcadas_revisao.add(indice_atual)
            st.rerun()

        if eh_caderno_erros:
            info_q = caderno_atual.get(q.get("id", ""), {})
            acertos_seg = info_q.get("acertos_seguidos", 0)
            vezes_err = info_q.get("vezes_errada", 1)
            st.caption(f"🎯 Progresso para dominar esta questão: **{acertos_seg}/2 acertos seguidos** (Errada {vezes_err}x anteriormente)")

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

        # --- FLUXO DO MODO PROVA REAL ---
        if eh_prova_real:
            if escolha != resposta_salva:
                if escolha is not None:
                    st.session_state.respostas_usuario[indice_atual] = escolha
                    st.rerun()

            col_limpar, _ = st.columns([1, 2])
            if resposta_salva is not None:
                if col_limpar.button("🧹 Limpar Marcação", key=f"limpar_{indice_atual}"):
                    del st.session_state.respostas_usuario[indice_atual]
                    st.rerun()

            st.caption("🔒 Modo Prova Real: navegue livremente pelo Cartão-Resposta à esquerda e entregue a prova quando terminar.")

        # --- FLUXO DO MODO TREINO / CADERNO DE ERROS / RECOMENDADO ---
        else:
            if not ja_confirmada_treino:
                if st.button("✅ Confirmar Resposta", type="primary"):
                    if escolha is None:
                        st.warning("⚠️ Selecione uma alternativa para confirmar ou use os botões abaixo para pular.")
                    else:
                        st.session_state.respostas_usuario[indice_atual] = escolha
                        acertou = (escolha[0] == q["correta"])
                        status_cad = registrar_resposta_no_caderno(q, acertou)
                        st.session_state.questoes_confirmadas[indice_atual] = status_cad
                        st.rerun()
            else:
                acertou_q = (resposta_salva[0] == q["correta"])
                status_c = st.session_state.questoes_confirmadas[indice_atual]
                if acertou_q:
                    st.success("✅ Resposta Correta!")
                    if status_c == "dominada":
                        st.success("🏆 **Questão Dominada!** Você acertou 2 vezes seguidas e ela saiu do Caderno de Erros!")
                    elif status_c == "progresso_1_de_2":
                        st.info("🎯 **Progresso no Caderno de Erros (1/2):** Acerte mais 1 vez seguida no próximo treino para eliminá-la!")
                else:
                    st.error(f"❌ Incorreto! A alternativa certa era a letra **{q['correta']}**.")
                    st.warning("📌 Questão salva/atualizada no **Caderno de Erros Inteligente** (0/2).")

                st.info(f"💡 **Explicação:** {q['explicacao']}")

        # --- RASCUNHO E CALCULADORA RÁPIDA NA TELA ---
        if "rascunhos" not in st.session_state:
            st.session_state.rascunhos = {}

        tem_rascunho_salvo = bool(st.session_state.rascunhos.get(indice_atual, "").strip())
        titulo_rascunho = "📝 Rascunho e Calculadora Rápida (com anotações)" if tem_rascunho_salvo else "📝 Rascunho e Calculadora Rápida"

        with st.expander(titulo_rascunho, expanded=False):
            col_calc1, col_calc2 = st.columns([3, 1.5])
            with col_calc1:
                expr_calc = st.text_input(
                    "Calculadora rápida:",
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
                f"Folha de rascunho — Questão {indice_atual + 1}:",
                value=texto_atual_rascunho,
                height=110,
                placeholder="Anote aqui fórmulas, equações ou passos intermediários...",
                key=f"rascunho_area_{indice_atual}_{id(st.session_state.questoes)}"
            )
            if novo_rascunho != texto_atual_rascunho:
                st.session_state.rascunhos[indice_atual] = novo_rascunho

        st.divider()

        # --- BARRA DE NAVEGAÇÃO INFERIOR ---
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
            if st.button("🏁 Entregar Prova", type="primary", use_container_width=True):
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
                f"⚠️ Atenção: você ainda tem **{em_branco}** questão(ões) em branco "
                f"e **{len(st.session_state.marcadas_revisao)}** marcada(s) para revisão."
            )
            c_conf1, c_conf2 = st.columns(2)
            if c_conf1.button("✔️ Entregar Mesmo Assim", type="primary", use_container_width=True):
                st.session_state.confirmar_entrega_branco = False
                finalizar_e_apurar_prova()
                st.rerun()
            if c_conf2.button("↩️ Voltar e Revisar", use_container_width=True):
                st.session_state.confirmar_entrega_branco = False
                st.rerun()

    # --- TELA DE RELATÓRIO FINAL ---
    else:
        if not st.session_state.get("prova_finalizada", False):
            finalizar_e_apurar_prova()

        if st.session_state.tempo_esgotado:
            st.error("⏰ **TEMPO ESGOTADO!** A prova foi encerrada automaticamente.")
        else:
            st.progress(1.0, text="Prova Concluída!")
            st.balloons()

        percentual = (st.session_state.acertos / total_questoes) * 100
        tempo_total = st.session_state.tempo_final or int(time.time() - st.session_state.inicio_prova)
        mins_t, segs_t = divmod(tempo_total, 60)
        horas_t, mins_t = divmod(mins_t, 60)
        tempo_formatado = f"{horas_t:02d}:{mins_t:02d}:{segs_t:02d}"

        if eh_prova_real:
            nome_modo = "Prova Real (ESA)"
        elif eh_caderno_erros:
            nome_modo = "Revisão Caderno de Erros"
        elif eh_recomendado:
            nome_modo = "Treino Recomendado do Dia"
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

        st.header("📊 Relatório Final de Desempenho")

        col1, col2, col3 = st.columns(3)
        col1.metric("Nota Final", f"{percentual:.1f}%")
        col2.metric("Acertos", f"{st.session_state.acertos} / {total_questoes}")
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
            st.write(f"Você teve **{len(st.session_state.erros)}** erro(s) ou questão(ões) em branco:")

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
                    label="📄 Baixar Erros da Sessão (.TXT)",
                    data=texto_relatorio_erros.encode("utf-8"),
                    file_name=f"revisao_esa_{carimbo_data}.txt",
                    mime="text/plain",
                    use_container_width=True
                )
            with col_exp2:
                st.download_button(
                    label="📕 Baixar Erros da Sessão (.PDF)",
                    data=pdf_relatorio_erros,
                    file_name=f"revisao_esa_{carimbo_data}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )

            for erro in st.session_state.erros:
                titulo_erro = f"❌ Questão {erro['numero']} — {erro['materia']} ({erro['nivel']})"
                with st.expander(titulo_erro, expanded=True):
                    st.markdown(f"**Enunciado:** {erro['pergunta']}")
                    st.error(f"**Sua resposta:** {erro['sua_resposta']}")
                    st.success(f"**Resposta correta:** {erro['correta']}")
                    st.info(f"💡 **Explicação:** {erro['explicacao']}")
        elif st.session_state.acertos > 0:
            st.success("🏆 Parabéns! Você gabaritou esta sessão e não cometeu nenhum erro!")

        st.divider()
        if eh_prova_real:
            if st.button("🔄 Realizar Nova Prova Real (ESA)", type="primary"):
                iniciar_prova_real()
                st.rerun()
        elif eh_caderno_erros:
            if len(carregar_caderno_erros()) > 0:
                if st.button("🧠 Continuar Treinando Caderno de Erros", type="primary"):
                    iniciar_treino_caderno_erros()
                    st.rerun()
            else:
                st.success("🎉 Você zerou todas as pendências do seu Caderno de Erros!")
        elif eh_recomendado:
            if st.button("🎯 Gerar Novo Treino Recomendado Atualizado", type="primary"):
                _, plano_atualizado = gerar_plano_estudos_inteligente(
                    carregar_historico(), carregar_caderno_erros(), materias_disponiveis, meta_dia_valor
                )
                iniciar_treino_recomendado(plano_atualizado)
                st.rerun()
        else:
            if st.button("🔄 Refazer Mesmo Simulado", type="primary"):
                materias_atuais = list(set(q["materia"] for q in st.session_state.questoes))
                niveis_atuais = list(set(q["nivel"] for q in st.session_state.questoes))
                tempo_min = max(1, st.session_state.tempo_limite_seg // 60)
                iniciar_novo_simulado(materias_atuais, niveis_atuais, total_questoes, tempo_min, True)
                st.rerun()

# ------------------------------------------------------------------------------
# ABA 2: CADERNO DE ERROS INTELIGENTE (REPETIÇÃO ESPAÇADA + EXPORTAÇÃO)
# ------------------------------------------------------------------------------
with aba_caderno:
    st.header("🧠 Caderno de Erros Inteligente")
    st.markdown(
        "Toda questão que você errar nos simulados fica armazenada aqui. "
        "Para eliminá-la do caderno, você precisa acertá-la **2 vezes seguidas**."
    )

    caderno = carregar_caderno_erros()

    if not caderno:
        st.success("🏆 Seu Caderno de Erros está vazio! Nenhuma questão pendente de revisão.")
    else:
        lista_caderno = list(caderno.values())
        lista_caderno.sort(key=lambda x: (x["acertos_seguidos"], -x["vezes_errada"]))

        c1, c2, c3 = st.columns(3)
        c1.metric("Pendentes", len(lista_caderno))
        quase_dominadas = sum(1 for x in lista_caderno if x["acertos_seguidos"] == 1)
        c2.metric("Quase Dominadas (1/2)", quase_dominadas)
        total_reincidencias = sum(x["vezes_errada"] for x in lista_caderno)
        c3.metric("Total de Erros Acumulados", total_reincidencias)

        if st.button(f"🚀 Iniciar Treino Focado nos {len(lista_caderno)} Erros", type="primary", use_container_width=True):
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
                file_name=f"caderno_erros_esa_{data_hoje_arq}.txt",
                mime="text/plain",
                use_container_width=True
            )
        with col_cad_exp2:
            st.download_button(
                label="📕 Exportar Caderno (.PDF)",
                data=pdf_caderno_exp,
                file_name=f"caderno_erros_esa_{data_hoje_arq}.pdf",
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
            titulo_card = f"{status_badge} | {item['materia']} ({item['nivel']}) — Errada {item['vezes_errada']}x"

            with st.expander(titulo_card):
                st.markdown(f"**Enunciado:** {item['pergunta']}")
                for alt in item["alternativas"]:
                    if alt.startswith(item["correta"]):
                        st.success(f"✅ {alt}")
                    else:
                        st.write(f"• {alt}")
                st.info(f"💡 **Explicação:** {item['explicacao']}")
                st.caption(f"Último erro registrado em: {item['ultimo_erro']}")

        st.divider()
        with st.expander("🗑️ Gerenciar Caderno de Erros"):
            st.warning("Esta ação apaga todas as questões salvas no arquivo caderno_erros.json.")
            if st.button("🗑️ Zerar Caderno de Erros"):
                limpar_caderno_erros()
                st.rerun()

# ------------------------------------------------------------------------------
# ABA 3: HISTÓRICO, CRONOGRAMA INTELIGENTE E GRÁFICOS DE EVOLUÇÃO
# ------------------------------------------------------------------------------
with aba_evolucao:
    st.header("🧭 Cronograma Inteligente (Diagnóstico de Fraquezas)")
    st.markdown(
        "Com base no seu histórico e no seu Caderno de Erros, o sistema prioriza as matérias com menor taxa de acerto "
        "e monta seu treino diário ideal automaticamente."
    )

    if ranking_fraquezas:
        tabela_prioridades = []
        for idx_p, r_item in enumerate(ranking_fraquezas, start=1):
            if r_item["taxa"] < 0:
                status_dom = "⚪ Ainda não praticada"
                aproveitamento_str = "—"
            elif r_item["taxa"] < 60:
                status_dom = "🔴 Crítica (Prioridade Máxima)"
                aproveitamento_str = f"{r_item['taxa']:.1f}% ({r_item['acertos']}/{r_item['total']})"
            elif r_item["taxa"] < 80:
                status_dom = "🟡 Em Desenvolvimento"
                aproveitamento_str = f"{r_item['taxa']:.1f}% ({r_item['acertos']}/{r_item['total']})"
            else:
                status_dom = "🟢 Consolidada"
                aproveitamento_str = f"{r_item['taxa']:.1f}% ({r_item['acertos']}/{r_item['total']})"

            tabela_prioridades.append({
                "Prioridade": f"#{idx_p}",
                "Matéria": r_item["materia"],
                "Aproveitamento": aproveitamento_str,
                "Erros Pendentes": r_item["pendentes"],
                "Diagnóstico": status_dom
            })
        st.dataframe(tabela_prioridades, use_container_width=True, hide_index=True)

        if plano_dia_inteligente:
            with st.container(border=True):
                st.subheader(f"📋 Plano Sugerido para Hoje ({meta_dia_valor} questões)")
                for p in plano_dia_inteligente:
                    niveis_str = " + ".join(p["niveis"])
                    st.write(f"• **{p['qtd']} questões de {p['materia']}** — Foco nos níveis: *{niveis_str}*")

                if st.button("🎯 Iniciar Treino Recomendado do Dia Agora", type="primary", use_container_width=True, key="btn_rec_aba3"):
                    iniciar_treino_recomendado(plano_dia_inteligente)
                    st.rerun()

    st.divider()
    st.header("📈 Histórico e Evolução de Desempenho")
    historico = historico_geral

    if not historico:
        st.info("📭 Nenhum simulado concluído ainda. Finalize um simulado na primeira aba para acompanhar sua evolução!")
    else:
        total_simulados = len(historico)
        media_geral = sum(item["nota_percentual"] for item in historico) / total_simulados
        melhor_nota = max(item["nota_percentual"] for item in historico)
        total_q_resolvidas = sum(item["total_questoes"] for item in historico)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Simulados Feitos", total_simulados)
        m2.metric("Média Geral", f"{media_geral:.1f}%")
        m3.metric("Melhor Nota", f"{melhor_nota:.1f}%")
        m4.metric("Questões Feitas", total_q_resolvidas)

        st.divider()

        st.subheader("📉 Evolução da Nota (%) por Simulado")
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

        st.subheader("🗂️ Registro Completo de Simulados")
        tabela_historico = []
        for idx, item in enumerate(reversed(historico), start=1):
            numero_real = total_simulados - idx + 1
            tabela_historico.append({
                "Simulado": f"#{numero_real}",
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
# ABA 4: EDITOR VISUAL E IMPORTAÇÃO EM LOTE DE QUESTÕES
# ------------------------------------------------------------------------------
with aba_editor:
    st.header("📥 Importação Rápida em Lote (JSON)")
    st.markdown(
        "Cole um pacote JSON com várias questões (ou envie um arquivo `.json`) para adicionar tudo de uma vez ao **`questoes.json`**, "
        "sem risco de quebrar a formatação e filtrando duplicadas automaticamente."
    )

    modo_lote_colar, modo_lote_arquivo = st.tabs(["📋 Colar Texto JSON", "📂 Enviar Arquivo .json"])

    with modo_lote_colar:
        texto_lote = st.text_area(
            "Cole aqui o bloco JSON das questões:",
            height=180,
            placeholder='[\n    {\n        "materia": "Matemática",\n        "nivel": "Iniciante",\n        "pergunta": "Quanto é $2 + 2$?",\n        "alternativas": ["A) 3", "B) 4", "C) 5", "D) 6", "E) 7"],\n        "correta": "B",\n        "explicacao": "2 + 2 = 4."\n    }\n]',
            key="input_lote_json"
        )
        if st.button("⚡ Importar Pacote JSON", type="primary", use_container_width=True):
            sucesso, mensagem, qtd_add, qtd_dup = processar_e_importar_lote(texto_lote, banco_completo)
            if not sucesso:
                st.error(f"❌ {mensagem}")
            else:
                if qtd_add > 0:
                    st.success(f"✅ **{qtd_add}** nova(s) questão(ões) importada(s) com sucesso! ({qtd_dup} duplicada(s) ignorada(s)).")
                    time.sleep(1.0)
                    st.rerun()
                else:
                    st.warning(f"⚠️ Nenhuma questão nova adicionada: todas as **{qtd_dup}** questões coladas já existiam no banco.")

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
                        st.success(f"✅ **{qtd_add}** nova(s) questão(ões) importada(s) do arquivo! ({qtd_dup} duplicada(s) ignorada(s)).")
                        time.sleep(1.0)
                        st.rerun()
                    else:
                        st.warning(f"⚠️ Todas as **{qtd_dup}** questões desse arquivo já estão no seu banco.")

    st.divider()

    st.header("➕ Adicionar Questão Individual")
    st.markdown("Preencha os campos abaixo para cadastrar uma única questão manualmente.")

    with st.form("form_nova_questao", clear_on_submit=True):
        col_f1, col_f2 = st.columns(2)

        with col_f1:
            opcoes_mat = materias_disponiveis + ["+ Nova Matéria..."]
            mat_selecionada = st.selectbox("Matéria:", options=opcoes_mat)
            nova_mat_digitada = st.text_input("Se escolheu 'Nova Matéria', digite o nome:")

        with col_f2:
            nivel_selecionado = st.selectbox("Nível de Dificuldade:", options=NIVEIS_ORDEM, index=1)
            correta_selecionada = st.selectbox("Alternativa Correta:", options=["A", "B", "C", "D", "E"])

        enunciado_input = st.text_area(
            "Enunciado da Questão (aceita fórmulas LaTeX entre $ ... $):",
            placeholder="Ex: Qual é o valor de $x$ na equação $2x + 6 = 14$?",
            height=100
        )

        st.markdown("**Alternativas:**")
        alt_a = st.text_input("Alternativa A:", placeholder="Digite o texto da letra A (sem precisar colocar 'A)')")
        alt_b = st.text_input("Alternativa B:", placeholder="Digite o texto da letra B")
        alt_c = st.text_input("Alternativa C:", placeholder="Digite o texto da letra C")
        alt_d = st.text_input("Alternativa D:", placeholder="Digite o texto da letra D")
        alt_e = st.text_input("Alternativa E:", placeholder="Digite o texto da letra E")

        explicacao_input = st.text_area(
            "Explicação / Resolução Comentada:",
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
                st.error("⚠️ Preencha todos os campos (matéria, enunciado, as 5 alternativas e a explicação) antes de salvar.")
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
                    st.success("✅ Questão salva com sucesso! O contador do banco já foi atualizado.")
                    time.sleep(0.8)
                    st.rerun()

    st.divider()

    st.subheader("🗂️ Consultar ou Excluir Questões Existentes")

    col_busca1, col_busca2 = st.columns([2, 1])
    with col_busca1:
        termo_busca = st.text_input("Buscar por palavra-chave no enunciado:", placeholder="Ex: logaritmo, Vargas, crase...")
    with col_busca2:
        filtro_mat_editor = st.selectbox("Filtrar matéria:", options=["Todas"] + materias_disponiveis)

    questoes_filtradas_editor = [
        (idx, q) for idx, q in enumerate(banco_completo)
        if (filtro_mat_editor == "Todas" or q["materia"] == filtro_mat_editor)
        and (not termo_busca.strip() or termo_busca.strip().lower() in q["pergunta"].lower())
    ]

    st.caption(f"Exibindo **{len(questoes_filtradas_editor)}** de **{len(banco_completo)}** questões no banco.")

    for idx_real, q_item in questoes_filtradas_editor[:30]:
        resumo_pergunta = q_item["pergunta"][:75] + ("..." if len(q_item["pergunta"]) > 75 else "")
        with st.expander(f"#{idx_real + 1} | {q_item['materia']} ({q_item['nivel']}) — {resumo_pergunta}"):
            st.markdown(f"**Enunciado:** {q_item['pergunta']}")
            for alt in q_item["alternativas"]:
                if alt.startswith(q_item["correta"]):
                    st.success(f"✅ {alt}")
                else:
                    st.write(f"• {alt}")
            st.info(f"💡 **Explicação:** {q_item['explicacao']}")

            if st.button("🗑️ Excluir esta questão", key=f"del_q_{q_item['id']}_{idx_real}"):
                novo_banco = [q for i, q in enumerate(banco_completo) if i != idx_real]
                salvar_banco_questoes(novo_banco)
                st.success("Questão removida do banco!")
                time.sleep(0.5)
                st.rerun()

    if len(questoes_filtradas_editor) > 30:
        st.info("ℹ️ Mostrando as primeiras 30 questões encontradas. Use a barra de busca acima para filtrar perguntas específicas.")

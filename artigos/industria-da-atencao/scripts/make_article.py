"""Monta a versão em formato de artigo a partir da Versão 2.
Uso: make_article.py base.docx srcdir saida.docx"""
import sys, io, re, unicodedata
from copy import deepcopy
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from docx.text.run import Run

base, srcdir, dst = sys.argv[1], sys.argv[2], sys.argv[3]
doc = docx.Document(base)
body = doc.element.body
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
PEND = []  # (paragraph, texto do comentário)

# ---------- utilidades ----------
def run_text(r):
    return "".join(t.text or "" for t in r.iter(qn("w:t")))
def runs_of(p_el):
    return [r for r in p_el.iter(qn("w:r")) if run_text(r)]
def ptext(p_el):
    return "".join(run_text(r) for r in runs_of(p_el))
def paras():
    return list(body.iter(qn("w:p")))
def find(sub, start=None, exact=False):
    m = [p for p in paras() if (ptext(p).strip() == sub if exact else sub in ptext(p)) and (start is None or ptext(p).strip().startswith(start))]
    assert len(m) == 1, f"{len(m)} parágrafos para {sub[:60]!r}"
    return m[0]
def set_run_text(r, s):
    ts = list(r.iter(qn("w:t")))
    ts[0].text = s
    ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in ts[1:]:
        t.getparent().remove(t)
def split_at(p_el, pos):
    acc = 0
    for r in runs_of(p_el):
        t = run_text(r)
        if acc < pos < acc + len(t):
            k = pos - acc; new = deepcopy(r)
            set_run_text(r, t[:k]); set_run_text(new, t[k:]); r.addnext(new); return
        acc += len(t)
def replace(p_el, old, new):
    full = ptext(p_el); i = full.find(old)
    assert i >= 0, f"não achei {old[:60]!r} em {full[:70]!r}"
    j = i + len(old); split_at(p_el, j); split_at(p_el, i)
    acc, sel = 0, []
    for r in runs_of(p_el):
        t = run_text(r)
        if acc >= i and acc + len(t) <= j: sel.append(r)
        acc += len(t)
    if new:
        set_run_text(sel[0], new); sel = sel[1:]
    for r in sel: r.getparent().remove(r)
def delete(p_el):
    p_el.getparent().remove(p_el)
def pend(p_el, text):
    PEND.append((p_el, text))
def set_runs(p_el, parts):
    """parts: [(texto, {'b':bool,'i':bool})]; usa a formatação do 1º run como base."""
    rs = runs_of(p_el)
    base_rpr = deepcopy(rs[0].find(qn("w:rPr"))) if rs and rs[0].find(qn("w:rPr")) is not None else OxmlElement("w:rPr")
    for e in list(base_rpr):
        if e.tag in (qn("w:b"), qn("w:bCs"), qn("w:i"), qn("w:iCs"), qn("w:highlight"), qn("w:shd")):
            base_rpr.remove(e)
    for r in list(p_el.iter(qn("w:r"))):
        r.getparent().remove(r)
    for text, fmt in parts:
        r = OxmlElement("w:r"); rpr = deepcopy(base_rpr)
        anchor = None
        for name in ("rStyle", "rFonts"):
            e = rpr.find(qn("w:" + name))
            if e is not None: anchor = e
        for flag, tag in (("i", "w:i"), ("b", "w:b")):
            if fmt.get(flag):
                el = OxmlElement(tag)
                if anchor is not None: anchor.addnext(el)
                else: rpr.insert(0, el)
        r.append(rpr)
        t = OxmlElement("w:t"); t.text = text
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve"); r.append(t)
        p_el.append(r)
def clone_after(anchor_el, model_el, parts):
    el = deepcopy(model_el); anchor_el.addnext(el); set_runs(el, parts); return el
def fonts_tnr(el):
    for rpr in el.iter(qn("w:rPr")):
        f = rpr.find(qn("w:rFonts"))
        if f is None:
            f = OxmlElement("w:rFonts"); rpr.insert(0, f)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            f.set(qn(a), "Times New Roman")

# ---------- 1. comentários antigos fora ----------
for tag in ("w:commentRangeStart", "w:commentRangeEnd"):
    for e in list(body.iter(qn(tag))): e.getparent().remove(e)
for e in list(body.iter(qn("w:commentReference"))):
    r = e.getparent(); r.getparent().remove(r)
for rId, rel in list(doc.part.rels.items()):
    if "comments" in rel.reltype.lower():
        doc.part.drop_rel(rId) if hasattr(doc.part, "drop_rel") else None
        doc.part.rels.pop(rId, None)

# ---------- 2. sem destaques de cor no texto ----------
for rpr in body.iter(qn("w:rPr")):
    for tag in ("w:highlight", "w:shd"):
        for e in rpr.findall(qn(tag)): rpr.remove(e)

# ---------- 3. cabeçalho de trabalho fora; título; abstract ----------
title = find("Quem controla a atenção?")
for p in paras():
    if p is title: break
    if p.getparent() is body: delete(p)
alt = find("Título provisório. Alternativa")
delete(alt)
pend(title, "Título provisório. Alternativa já discutida: “A indústria da atenção em escala global: uma leitura pela Teoria da Dependência de Recursos”. Antes da submissão: aplicar o template do periódico, decidir a norma (APA ou ABNT) e retirar a identificação dos autores.")
title_en = clone_after(title, title, [("Who controls attention? How the major communication groups extend into Brazil", {"i": True})])
pend(title_en, "Título, abstract e keywords em inglês traduzidos do resumo: revisar.")

impl = find("Implicações: [completar depois da discussão]")
set_runs(impl, [("Implicações: ", {"b": True}), ("Os resultados indicam que, no Brasil, a escolha de agência é, na maior parte dos casos, uma escolha entre poucos grupos globais, e que o debate sobre concentração na comunicação, hoje centrado nos veículos, pode incluir esses intermediários.", {})])
pend(impl, "Implicações redigidas a partir das considerações finais (§3). Ajustar depois de escrever a discussão.")

kw = find("Palavras-chave:", start="Palavras-chave:")
res_head = find("Resumo", exact=True)
abs_head = clone_after(kw, res_head, [("Abstract", {})])
prev = abs_head
model = find("Objetivo: Este artigo descreve")
for label, text in [
    ("Purpose: ", "This article describes and analyzes the size, control and reach of the world’s six largest communication and marketing groups through the lens of Resource Dependence Theory and examines how this structure extends into the Brazilian market."),
    ("Design/methodology: ", "Qualitative, descriptive study based on regulatory filings and annual reports of Omnicom, Publicis, WPP, Dentsu, Havas and Accenture Song for 2025 and 2026, on the Cenp-Meios 2025 ranking, and on a literature review of 737 documents from Scopus and Web of Science."),
    ("Findings: ", "The six groups bring together hundreds of legal entities under a few brands; control is split between dispersed capital held by asset managers, with the same managers present in competing groups, and family blocs; Alphabet, Meta and Apple act at the same time as clients, suppliers and destinations of the groups’ spending; and 13 of the 20 agencies that bought the most media in Brazil in 2025 belong to these groups."),
    ("Implications: ", "In Brazil, choosing an agency is mostly a choice among a few global groups, and the debate on media concentration, now centered on media outlets, could include these intermediaries."),
    ("Originality/value: ", "The article shifts the analysis of the attention economy from platforms to the intermediaries that concentrate the purchase of advertising attention, using verifiable primary data."),
    ("Keywords: ", "attention economy; resource dependence; communication groups; advertising; Brazil."),
]:
    prev = clone_after(prev, model, [(label, {"b": True}), (text, {})])

# ---------- 4. notas de orientação e marcadores ----------
p = find("Nota: a posição", start="Nota:"); a = p.getprevious(); delete(p)
pend(find("Há, contudo, uma explicação rival"), "Posição adotada: o artigo complementa, e não contesta, von Nordenflycht (2011). Confirmar depois de fichar o texto. Fichar também von Nordenflycht e Silk e King (marcas [ficha] retiradas deste parágrafo).")
p = find("Nota: o nome do desenho", start="Nota:"); delete(p)
pend(find("Trata-se de pesquisa qualitativa"), "Desenho nomeado como pesquisa documental + revisão de literatura (e não revisão multivocal). Confirmar com o orientador.")

p = find("Há, contudo, uma explicação rival")
replace(p, " [ficha]", ""); replace(p, " [ficha]", "")

p = find("p. [conferir no livro]")
replace(p, ", p. [conferir no livro]", "")
pend(p, "Faltou a página desta citação de Pfeffer e Salancik (1978/2003). Incluir depois de conferir no livro.")

p = find("unidade da Accenture plc.")
t = ptext(p); i = t.find(" [CONFERIR: indicar a fonte do critério"); j = t.find("].", i) + 2
replace(p, t[i:j], "")
pend(p, "Indicar a fonte do critério de seleção (provavelmente o Ad Age Agency Report 2026, citado na nota da Tabela 3).")

p = find("A busca sistemática foi realizada")
t = ptext(p); i = t.find(" [CONFERIR: confirmar se 480 e 633"); j = t.find("]", i) + 1
replace(p, t[i:j], "")
pend(p, "Confirmar se 480 (Scopus) e 633 (Web of Science) são os resultados das expressões do Apêndice A. Decidir sobre a SPELL, montar o fluxograma PRISMA (Page et al., 2021) e explicar o rótulo 2025–2027.")
delete(find("[CONFERIR: incluir a SPELL", start="[CONFERIR"))

for old, new, note in [
    ("[recontar antes da submissão]", "Contagens indicadas como aproximadas (c.)", "Recontar as entidades da WPP e da Havas antes da submissão."),
    ("[substituir pelos dados do relatório anual da WPP]", "Fonte indicada na nota da Tabela 4", "Substituir os dados da WPP (agregador) pelos do relatório anual."),
    ("[confirmar em fonte societária]", "Classificação baseada em fontes das empresas e da imprensa setorial", "Confirmar os vínculos das agências brasileiras em fonte societária."),
]:
    p = find(old); replace(p, old, new); pend(p, note)

p = find("nº 510/2016 [CONFERIR no texto da resolução]")
replace(p, " [CONFERIR no texto da resolução]", "")
pend(p, "Conferir o artigo da Resolução CNS 510/2016 (art. 1º, parágrafo único, incisos II e III).")

p = find("(n = 737 documentos após a remoção de duplicados)")
t = ptext(p); i = t.find(" [CONFERIR: os totais"); j = t.find("]", i) + 1
replace(p, t[i:j], "")
pend(p, "Os totais por período somam 736, e o corpus tem 737. Indicar nesta nota o documento que não entra em nenhum período.")

p = find("as outras sete são independentes")
t = ptext(p); i = t.find(" [CONFERIR: classificação preliminar"); j = t.find("]", i) + 1
replace(p, t[i:j], "")
pend(p, "Classificação das agências ainda preliminar: confirmar os vínculos de Gut, We e demais independentes.")

p = find("[ideia a desenvolver por vocês]")
replace(p, " [ideia a desenvolver por vocês]", "")
pend(p, "Desenvolver: a parceria da WPP com o Google como cooptação de um fornecedor do qual o grupo depende. A discussão é a seção mais curta do artigo.")

p = find("(Bezerra, 2023) [ficha]")
replace(p, " [ficha]", ""); pend(p, "Fichar Bezerra (2023) para confirmar esta afirmação e a página.")
p = find("Converge com Bezerra (2023) [ficha]")
replace(p, " [ficha]", "")

p = find("[completar com cuidado: não é o foco do artigo]")
replace(p, " [completar com cuidado: não é o foco do artigo]", "")
pend(p, "Implicação para reguladores: manter breve, porque não é o foco do artigo.")

# Ressalvas viram frases normais
for start, new_first in [("Ressalva: as contagens", "As contagens"), ("Ressalva: os percentuais", "Os percentuais"), ("Ressalva: Havas e Dentsu", "Havas e Dentsu")]:
    p = find(start, start="Ressalva:"); replace(p, start, new_first)
p = find("Ressalva: as receitas publicitárias", start="Ressalva:")
set_runs(p, [("As receitas publicitárias de Alphabet e Meta foram obtidas em Statista e WARC, e a informação sobre a conta global da Meta é de 2021.", {})])
pend(p, "Conferir as receitas publicitárias nos 10-K de Alphabet e Meta e se a conta da Meta continua na Spark Foundry.")

# ---------- 5. Tabelas 1 e 2 saem da introdução e vão para o 3.4 ----------
start = find("Uma análise de 737 documentos indexados"); stop = find("Essa trajetória deixou em segundo plano")
moving = []; el = start.getnext()
while el is not stop:
    moving.append(el); el = el.getnext()
dest = find("A busca sistemática foi realizada")
for el in moving:
    dest.addnext(el); dest = el
pend(start, "As Tabelas 1 e 2 foram levadas para a seção 3.4. Se preferirem, citem aqui “(ver Tabela 1, na seção 3.4)”.")

# ---------- 6. tabelas e figura que faltavam ----------
def import_block(fname, old_label, new_label, after_el, keep_until):
    s = docx.Document(f"{srcdir}/{fname}"); sb = s.element.body
    els = []
    for el in sb:
        if el.tag == qn("w:sectPr"): continue
        txt = "".join(x.text or "" for x in el.iter(qn("w:t")))
        if el.tag == qn("w:p") and txt.strip().startswith(keep_until): break
        if el.tag == qn("w:p") and not txt.strip() and not el.findall(".//" + "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
            continue
        els.append(deepcopy(el))
    for el in els:
        for blip in el.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
            rid = blip.get(qn("r:embed")); img = s.part.related_parts[rid]
            new_rid, _ = doc.part.get_or_add_image(io.BytesIO(img.blob))
            blip.set(qn("r:embed"), new_rid)
        fonts_tnr(el)
    first = els[0]
    for r in runs_of(first):
        if old_label in run_text(r):
            set_run_text(r, run_text(r).replace(old_label, new_label)); break
    a = after_el
    for el in els:
        a.addnext(el); a = el
    return els

import_block("t3_tamanho.docx", "Tabela 1", "Tabela 3", find("Os seis grupos têm escalas muito diferentes"), "Ressalvas")
import_block("fig1.docx", "Figura 1", "Figura 1", find("Não há um modelo único de organização"), "Como a figura foi construída")
import_block("t5_alcance.docx", "Tabela 2", "Tabela 5", find("O alcance dos grupos é global"), "Como a tabela foi construída")
import_block("t6_plataformas.docx", "Tabela 3", "Tabela 6", find("Alphabet, Meta e Apple relacionam-se"), "Como a tabela foi construída")
import_block("t7_brasil.docx", "Tabela 5", "Tabela 7", find("As listas regulatórias mostram"), "Como a tabela foi construída")
pend(find("Os seis grupos têm escalas muito diferentes"), "Tabelas 3, 5, 6, 7 e Figura 1 importadas dos arquivos do Drive, com as notas originais. As referências citadas na nota da Tabela 3 (Accenture plc, Dentsu Group Inc., Havas N.V., Omnicom Group Inc., Publicis Groupe S.A., The Stable, WPP plc) ainda não estão na lista e usam nomes diferentes das outras tabelas (Accenture, Havas, Omnicom…). Unificar os nomes e as letras dos anos (2026a, 2026b…) em todo o artigo.")

# ---------- 7. referências ----------
ref_head = find("Referências", exact=True); ap_head = find("Apêndice A", start="Apêndice A")
delete(find("[INCLUIR nesta lista", start="[INCLUIR"))
refs, el = [], ref_head.getnext()
while el is not ap_head:
    nxt = el.getnext()
    if el.tag == qn("w:p") and ptext(el).strip(): refs.append(el)
    el = nxt
model_ppr = deepcopy(refs[0].find(qn("w:pPr")))
have = {re.sub(r"\s+", " ", ptext(r)).strip() for r in refs}
added = 0
for fname in ("t5_alcance.docx", "t6_plataformas.docx", "t7_brasil.docx", "fig1.docx", "t4_acionistas.docx"):
    s = docx.Document(f"{srcdir}/{fname}"); on = False
    for p in s.paragraphs:
        t = re.sub(r"\s+", " ", p.text).strip()
        if t == "Referências": on = True; continue
        if on and t and t not in have:
            e = deepcopy(p._p); old = e.find(qn("w:pPr"))
            if old is not None: e.remove(old)
            e.insert(0, deepcopy(model_ppr)); fonts_tnr(e)
            refs.append(e); have.add(t); added += 1
def key(e):
    t = unicodedata.normalize("NFD", ptext(e)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", "", t)
for e in refs:
    if e.getparent() is not None: e.getparent().remove(e)
a = ref_head
for e in sorted(refs, key=key):
    a.addnext(e); a = e
for start, note in [("Compagnie de l", "Completar título, data e URL do documento citado na nota da Tabela 4."),
                    ("Meio & Mensagem. (2026, 8 de abril)", "Completar o título exato da matéria e a URL."),
                    ("Omnicom Group Inc. (2025)", "Completar título, data e URL do comunicado da conclusão da fusão com a IPG. Unificar o nome do autor com “Omnicom” das Tabelas 5 e 6."),
                    ("Bezerra, G. M. P.", "Faltam as páginas."),
                    ("Wu, T. (2016)", "Livro ainda não obtido (estava em vermelho)."),
                    ("Wu, T. (2019)", "Conferir a referência (estava em amarelo).")]:
    p = find(start, start=start)
    for mk in (" [CONFERIR: título, data e URL do documento citado na nota da Tabela 4]", " [CONFERIR: título exato da matéria e URL]",
               " [CONFERIR: título, data e URL do comunicado sobre a conclusão da fusão com a IPG]", " [páginas]"):
        if mk in ptext(p): replace(p, mk, "")
    pend(p, note)

# ---------- 8. checagem de sobras ----------
left = [ptext(p) for p in paras() if re.search(r"\[(CONFERIR|ficha|completar|páginas|INCLUIR|ideia|recontar|substituir|confirmar|conferir)", ptext(p))]
assert not left, left

# ---------- 9. comentários de pendência ----------
for p_el, text in PEND:
    rs = runs_of(p_el)
    para = Paragraph(p_el, doc._body)
    doc.add_comment([Run(rs[0], para), Run(rs[-1], para)] if len(rs) > 1 else Run(rs[0], para), text=text, author="Claude", initials="CL")

doc.core_properties.author = ""; doc.core_properties.last_modified_by = ""
doc.core_properties.title = "Quem controla a atenção?"
doc.save(dst)
print("pendências como comentário:", len(PEND), "| referências acrescentadas:", added, "| total de referências:", len(refs))

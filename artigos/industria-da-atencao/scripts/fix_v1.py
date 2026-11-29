"""Correções de consistência na Versão 1 do artigo. Uso: fix_v1.py entrada.docx saida.docx"""
import sys
from copy import deepcopy
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

src, dst = sys.argv[1], sys.argv[2]
doc = docx.Document(src)
body = doc.element.body
LOG = []

def run_text(r):
    return "".join(t.text or "" for t in r.iter(qn("w:t")))

def runs_of(p):
    return [r for r in p._p.iter(qn("w:r")) if run_text(r)]

def ptext(p):
    return "".join(run_text(r) for r in runs_of(p))

def allp():
    return [Paragraph(el, None) for el in body.iter(qn("w:p"))]

def find(sub, start=None):
    m = [p for p in allp() if sub in ptext(p) and (start is None or ptext(p).startswith(start))]
    assert len(m) == 1, f"{len(m)} parágrafos para: {sub[:60]!r}"
    return m[0]

def set_run_text(r, s):
    ts = list(r.iter(qn("w:t")))
    ts[0].text = s
    ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in ts[1:]:
        t.getparent().remove(t)

def split_at(p, pos):
    acc = 0
    for r in runs_of(p):
        t = run_text(r)
        if acc < pos < acc + len(t):
            k = pos - acc
            new = deepcopy(r)
            set_run_text(r, t[:k]); set_run_text(new, t[k:])
            r.addnext(new)
            return
        acc += len(t)

AFTER_HL = ["u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs", "em", "lang", "eastAsianLayout", "specVanish", "oMath"]

def get_rpr(r):
    rpr = r.find(qn("w:rPr"))
    if rpr is None:
        rpr = OxmlElement("w:rPr"); r.insert(0, rpr)
    return rpr

def highlight(r):
    rpr = get_rpr(r)
    for tag in ("w:highlight", "w:shd"):
        for e in rpr.findall(qn(tag)):
            rpr.remove(e)
    hl = OxmlElement("w:highlight"); hl.set(qn("w:val"), "cyan")
    for name in AFTER_HL:
        e = rpr.find(qn("w:" + name))
        if e is not None:
            e.addprevious(hl); return
    rpr.append(hl)

def replace(p, old, new, mark=True):
    full = ptext(p)
    i = full.find(old)
    assert i >= 0, f"não achei {old[:60]!r} em {full[:60]!r}"
    j = i + len(old)
    split_at(p, j); split_at(p, i)
    acc, sel = 0, []
    for r in runs_of(p):
        t = run_text(r)
        if acc >= i and acc + len(t) <= j:
            sel.append(r)
        acc += len(t)
    assert "".join(run_text(r) for r in sel) == old
    if new:
        set_run_text(sel[0], new)
        if mark:
            highlight(sel[0])
        rest = sel[1:]
    else:
        rest = sel
    for r in rest:
        r.getparent().remove(r)
    LOG.append(f"- {old[:70]!r} → {new[:70]!r}")

def set_runs(p, parts):
    """Reescreve o parágrafo com partes [(texto, itálico)], destacadas em ciano."""
    rs = runs_of(p)
    base = deepcopy(get_rpr(rs[0])) if rs else OxmlElement("w:rPr")
    for e in list(base):
        if e.tag in (qn("w:i"), qn("w:iCs"), qn("w:highlight"), qn("w:shd")):
            base.remove(e)
    for r in list(p._p.iter(qn("w:r"))):
        r.getparent().remove(r)
    for text, ital in parts:
        r = OxmlElement("w:r")
        rpr = deepcopy(base)
        if ital:
            i_el = OxmlElement("w:i")
            anchor = None
            for name in ("rStyle", "rFonts", "b", "bCs"):
                e = rpr.find(qn("w:" + name))
                if e is not None:
                    anchor = e
            if anchor is not None:
                anchor.addnext(i_el)
            else:
                rpr.insert(0, i_el)
        r.append(rpr)
        t = OxmlElement("w:t"); t.text = text
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        r.append(t)
        p._p.append(r)
        highlight(r)
    LOG.append(f"- reescrito: {''.join(x for x, _ in parts)[:80]!r}")

def insert_after(p, parts):
    el = deepcopy(p._p)
    p._p.addnext(el)
    np_ = Paragraph(el, None)
    set_runs(np_, parts)
    return np_

def delete(p):
    LOG.append(f"- apagado: {ptext(p)[:80]!r}")
    p._p.getparent().remove(p._p)

# Legenda da cor nova
leg = find("VERMELHO = NÃO CONSEGUIMOS")
insert_after(leg, [("AZUL-CLARO = corrigido na revisão de consistência de 29/11/2026 (conferir e tirar o destaque)", False)])

# Título e resumo
replace(find("Quem controla a atenção?"), "comunicaçãose se", "comunicação se")
replace(find("Objetivo: Este artigo descreve"), "essa estrutura e dinamica  se projeta", "essa estrutura se projeta")
replace(find("Método: Pesquisa qualitativa"), "736 documentos", "737 documentos")

# Nota da Tabela 1 (termos): 737 x soma 736
replace(find("não somam 100%."), "não somam 100%.", "não somam 100%. [CONFERIR: os totais por período somam 736; indicar o documento que não entra em nenhum período, por exemplo por não ter ano de publicação.]")

# 2.1 frase circular
replace(find("cuja alocação eficiente"), "cuja alocação eficiente entre as inúmeras fontes que disputam por ela", "cuja distribuição entre as inúmeras fontes que a disputam")

# 2.2 referências coladas no fim do parágrafo
p = find("Para evitar esse risco, o artigo deriva")
t = ptext(p); k = t.find("Rossetto, C. R., & Rossetto")
replace(p, t[k:], "")

# 2.3 Silk e King: ano da versão publicada
replace(find("Silk e King (2009), por sua vez"), "Silk e King (2009)", "Silk e King (2013)")

# 3.1 Adams já fichado
replace(find("(Adams et al., 2017) [ficha]"), "(Adams et al., 2017) [ficha]", "(Adams et al., 2017)")

# 3.2 nota com número antigo
replace(find("citado na nota da Tabela 1]"), "citado na nota da Tabela 1]", "citado na nota da Tabela 3]")

# 3.4 método da revisão
p = find("A busca sistemática foi realizada em 21 de outubro")
replace(p, "com as expressões apresentadas no Apêndice A.", "com as expressões apresentadas no Apêndice A, restritas às áreas temáticas selecionadas em cada base e, na Scopus, ao tipo de documento artigo. As expressões excluem termos de outros campos que também usam a palavra atenção, como attention-based view, déficit de atenção e atenção visual. [CONFERIR: confirmar se 480 e 633 são os resultados das expressões do Apêndice A.]")
replace(p, "736 documentos", "737 documentos")
replace(p, "(Tabela 6)", "(Tabela 1)")
replace(p, "(Tabela 7)", "(Tabela 2)")

# 3.6 limites
replace(find("A Tabela 6 mede o uso relativo"), "A Tabela 6", "A Tabela 1")

# Ética
replace(find("dispensa apreciação por Comitê de Ética"), "[CONFERIR: artigo da Resolução CNS 510/2016]", "nos termos do art. 1º, parágrafo único, incisos II e III, da Resolução CNS nº 510/2016 [CONFERIR no texto da resolução]")

# Quadro 1: coluna Fonte
quadro = [tb for tb in doc.tables if "Conceito da TDR" in "".join(c.text for c in tb.rows[0].cells)]
assert len(quadro) == 1
QMAP = {"Tabela 1": "Tabela 3", "Tabela 1, Figura 1": "Tabela 3, Figura 1", "Tabela 2": "Tabela 5", "Tabela 3": "Tabela 6", "Tabela 5, ranking Cenp-Meios": "Tabela 7, ranking Cenp-Meios"}
for row in quadro[0].rows[1:]:
    for cell in row.cells:
        for cp in cell.paragraphs:
            tx = ptext(cp).strip()
            if tx in QMAP:
                replace(cp, tx, QMAP[tx])

# Resultados: chamadas de tabela
for start, pairs in [
    ("Os seis grupos têm escalas muito diferentes", [("(Tabela 1)", "(Tabela 3)")]),
    ("Por trás de poucas marcas há centenas", [("(Tabela 1)", "(Tabela 3)")]),
    ("Não há um modelo único de organização", [("(Tabela 1; Figura 1)", "(Tabela 3; Figura 1)")]),
    ("O alcance dos grupos é global", [("(Tabela 2)", "(Tabela 5)")]),
    ("Alphabet, Meta e Apple relacionam-se", [("(Tabela 3)", "(Tabela 6)")]),
    ("As listas regulatórias mostram", [("(Tabela 5)", "(Tabela 7)")]),
    ("Essa presença não encontra barreira legal", [("(Tabela 5)", "(Tabela 7)")]),
]:
    p = find(start, start=start)
    for o, n in pairs:
        replace(p, o, n)

# Discussão: Pfeffer (1972) como citação de segunda mão, igual ao 2.2
replace(find("(Hillman et al., 2009; Pfeffer, 1972)"), "(Hillman et al., 2009; Pfeffer, 1972)", "(Pfeffer, 1972, como citado em Hillman et al., 2009)")
replace(find("Confirma Pfeffer (1972) e Hillman et al. (2009)"), "Confirma Pfeffer (1972) e Hillman et al. (2009)", "Confirma Hillman et al. (2009), que retoma Pfeffer (1972)")

# Referências
delete(find("Merger as a response to organizational interdependence", start="Pfeffer, J. (1972)"))
p = find("The external control of organizations", start="Pfeffer, J., & Salancik")
replace(p, "(1978)", "(2003)")
replace(p, "Harper & Row.", "Stanford University Press. (Obra original publicada em 1978)")
replace(find("Uma visão complementar", start="Rossetto, C. R."), ". [páginas]", ", Artigo 7. https://doi.org/10.1590/S1676-56482005000100010")
replace(find("More than a metaphor", start="Wry, T."), ". [páginas]", ", 439–486. https://doi.org/10.1080/19416520.2013.781862")
set_runs(find("How concentrated is the U.S.", start="Silk, A. J."), [
    ("Silk, A. J., & King, C. (2013). How concentrated is the U.S. advertising and marketing services industry? Myth versus reality. ", False),
    ("Journal of Current Issues & Research in Advertising, 34", True), ("(1), 166–193.", False)])
set_runs(find("Understanding social media logic", start="van Dijck"), [
    ("van Dijck, J., Poell, T., & de Waal, M. (2018). ", False),
    ("The platform society: Public values in a connective world", True), (". Oxford University Press.", False)])
insert_after(find("Power imbalance, mutual dependence", start="Casciaro, T."), [
    ("Compagnie de l’Odet. (2026). [CONFERIR: título, data e URL do documento citado na nota da Tabela 4]", False)])
om = insert_after(find("Instafame", start="Marwick, A. E."), [
    ("Meio & Mensagem. (2026, 8 de abril). ", False), ("Ranking Cenp-Meios 2025", True), (". [CONFERIR: título exato da matéria e URL]", False)])
insert_after(om, [("Omnicom Group Inc. (2025). [CONFERIR: título, data e URL do comunicado sobre a conclusão da fusão com a IPG]", False)])
insert_after(find("The age of surveillance capitalism", start="Zuboff, S."), [
    ("[INCLUIR nesta lista, em ordem alfabética, os documentos das empresas e as fontes setoriais citados nas notas das Tabelas 3 a 7, como Accenture (2026), Alphabet (2026b, 2026c), Apple (2026), Dentsu Group (2026), Havas (2026c), HoldingsIntel (2026), Meta Platforms (2026), Publicis Groupe (2026c), Simply Wall St (2026) e Vanguard Portfolio Management (2026).]", False)])

# Apêndice A: só as expressões usadas de fato
delete(find('"digital attention economy"', start="Scopus:"))
p = find('TITLE-ABS-KEY ( "attention economy" OR "attention economies"')
t = ptext(p); k = t.find("TITLE-ABS-KEY")
replace(p, t[:k], "Scopus: ")

doc.save(dst)
print(f"{len(LOG)} alterações")
print("\n".join(LOG))
